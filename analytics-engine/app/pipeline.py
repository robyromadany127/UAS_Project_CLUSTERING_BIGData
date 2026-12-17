"""End-to-end orchestration pipeline for Big Data Ingestion, Statistical Diagnostics, 4-Model Clustering & Visualization."""
from __future__ import annotations

import json
import os
import pickle
import time
from pathlib import Path
from typing import Any, Callable

import duckdb
import numpy as np
import pandas as pd
import psutil
from sklearn.preprocessing import PowerTransformer, RobustScaler

from app.clustering import compute_shap_explainability, run_all_models, run_optimal_k_sweep
from app.ingestion import FEATURES_PARQUET, run_ingestion
from app.stats_tests import (
    compute_distribution_diagnostics,
    compute_hopkins_statistic,
    compute_mahalanobis_outliers,
    compute_posthoc_validation,
    compute_vif_and_adequacy,
)
from app.visualizer import generate_all_figures

RESULTS_DIR = Path(os.getenv("RESULTS_DIR", "/app/results"))
FIGURES_DIR = RESULTS_DIR / "figures"

ALL_BEHAVIORAL_FEATURES = [
    "recency_days",
    "frequency",
    "monetary",
    "avg_order_value",
    "tenure_days",
    "basket_entropy",
    "avg_items_per_order",
    "cancellation_rate",
]


def _run_scalability_benchmark(selected_cols: list[str]) -> list[dict[str, Any]]:
    """Measure ingestion + clustering runtime & RSS RAM across scales (10k, 100k, 500k, full)."""
    from app.ingestion import CLEAN_PARQUET
    import umap
    import igraph as ig
    import leidenalg
    from sklearn.cluster import MiniBatchKMeans

    if not CLEAN_PARQUET.exists():
        return []

    con = duckdb.connect(":memory:")
    total_clean = con.execute(f"SELECT COUNT(*) FROM read_parquet('{CLEAN_PARQUET.as_posix()}');").fetchone()[0]
    scales = [10_000, 100_000, 500_000, total_clean]
    proc = psutil.Process()
    rows: list[dict[str, Any]] = []

    for sz in scales:
        t0 = time.perf_counter()
        t_ing0 = time.perf_counter()
        q = f"""
        WITH base AS (
            SELECT * FROM read_parquet('{CLEAN_PARQUET.as_posix()}') LIMIT {int(sz)}
        ),
        ref_date AS (
            SELECT MAX(InvoiceDate) + INTERVAL '1 day' AS snapshot_ts FROM base WHERE NOT is_cancelled
        ),
        inv_stats AS (
            SELECT customer_id, COUNT(DISTINCT invoice) AS total_inv,
                   COUNT(DISTINCT CASE WHEN is_cancelled THEN invoice END) AS canc_inv
            FROM base GROUP BY customer_id
        ),
        comp AS (
            SELECT customer_id, invoice, stock_code, stock_prefix, InvoiceDate, line_total
            FROM base WHERE NOT is_cancelled AND Quantity > 0 AND Price > 0
        ),
        cat_c AS (
            SELECT customer_id, stock_prefix, COUNT(*) AS cn, SUM(COUNT(*)) OVER (PARTITION BY customer_id) AS tn
            FROM comp GROUP BY customer_id, stock_prefix
        ),
        ent AS (
            SELECT customer_id, -SUM((cn*1.0/tn)*LN(cn*1.0/tn)) AS basket_entropy FROM cat_c GROUP BY customer_id
        ),
        ord_i AS (
            SELECT customer_id, invoice, COUNT(DISTINCT stock_code) AS n_i FROM comp GROUP BY customer_id, invoice
        ),
        ord_a AS (
            SELECT customer_id, AVG(n_i) AS avg_items_per_order FROM ord_i GROUP BY customer_id
        ),
        rfm AS (
            SELECT customer_id,
                   DATE_DIFF('day', MAX(InvoiceDate), (SELECT snapshot_ts FROM ref_date))::DOUBLE AS recency_days,
                   COUNT(DISTINCT invoice)::DOUBLE AS frequency,
                   SUM(line_total)::DOUBLE AS monetary,
                   (SUM(line_total)/NULLIF(COUNT(DISTINCT invoice),0))::DOUBLE AS avg_order_value,
                   (DATE_DIFF('day', MIN(InvoiceDate), MAX(InvoiceDate))+1)::DOUBLE AS tenure_days
            FROM comp GROUP BY customer_id
        )
        SELECT r.recency_days, r.frequency, r.monetary, r.avg_order_value, r.tenure_days,
               COALESCE(e.basket_entropy,0.0) AS basket_entropy,
               COALESCE(o.avg_items_per_order,1.0) AS avg_items_per_order,
               COALESCE(i.canc_inv*1.0/NULLIF(i.total_inv,0),0.0) AS cancellation_rate
        FROM rfm r
        LEFT JOIN ent e ON r.customer_id=e.customer_id
        LEFT JOIN ord_a o ON r.customer_id=o.customer_id
        LEFT JOIN inv_stats i ON r.customer_id=i.customer_id
        WHERE r.monetary > 0 AND r.frequency >= 1;
        """
        df_sub = con.execute(q).df()
        t_ing = time.perf_counter() - t_ing0

        X_sub = PowerTransformer(method="yeo-johnson").fit_transform(df_sub[selected_cols].to_numpy(dtype=float))
        X_sub = RobustScaler().fit_transform(X_sub)

        MiniBatchKMeans(n_clusters=4, batch_size=512, n_init=5, random_state=42).fit(X_sub)
        if len(X_sub) >= 50:
            red = umap.UMAP(n_neighbors=min(30, len(X_sub) - 1), min_dist=0.0, n_components=2, random_state=42)
            red.fit(X_sub)
            adj = red.graph_.tocoo()
            msk = adj.row < adj.col
            g = ig.Graph(n=len(X_sub), edges=list(zip(adj.row[msk].tolist(), adj.col[msk].tolist())), directed=False)
            g.es["weight"] = adj.data[msk].tolist()
            leidenalg.find_partition(g, leidenalg.RBConfigurationVertexPartition, weights="weight", resolution_parameter=0.25, seed=42)

        t_tot = time.perf_counter() - t0
        rss = proc.memory_info().rss / (1024 * 1024)
        rows.append(
            {
                "raw_rows": int(sz),
                "customers": int(len(df_sub)),
                "ingestion_seconds": round(t_ing, 3),
                "total_seconds": round(t_tot, 3),
                "peak_rss_mib": round(rss, 2),
            }
        )
    con.close()
    return rows


def run_full_pipeline(progress_cb: Callable[[str, int, str], None] | None = None) -> dict[str, Any]:
    """Run all 8 stages of the statistical clustering pipeline and persist artifacts."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    def emit(stage: str, pct: int, msg: str) -> None:
        print(f"[{pct:3d}%] {stage}: {msg}", flush=True)
        if progress_cb is not None:
            progress_cb(stage, pct, msg)

    t_all = time.perf_counter()

    # Stage 1: Ingestion
    emit("ingestion", 10, "Membaca 1,06M baris UCI Online Retail II & agregasi DuckDB/Parquet...")
    ingestion_stats = run_ingestion()

    df_raw = pd.read_parquet(FEATURES_PARQUET)

    # Stage 2: Pre-Transformation & VIF/KMO/Bartlett
    emit("stat_prechecks", 22, "Menjalankan uji VIF, KMO, Bartlett, transformasi Yeo-Johnson & RobustScaler...")
    pt_all = PowerTransformer(method="yeo-johnson", standardize=False)
    rs_all = RobustScaler()
    X_tr_all = rs_all.fit_transform(pt_all.fit_transform(df_raw[ALL_BEHAVIORAL_FEATURES].to_numpy(dtype=float)))
    df_scaled_all = pd.DataFrame(X_tr_all, columns=ALL_BEHAVIORAL_FEATURES)

    vif_info = compute_vif_and_adequacy(df_scaled_all, vif_threshold=5.0)
    selected_cols: list[str] = vif_info["selected_features"]

    # Refit transformer/scaler cleanly on final VIF-pruned feature set
    pt_sel = PowerTransformer(method="yeo-johnson", standardize=False)
    rs_sel = RobustScaler()
    X_model = rs_sel.fit_transform(pt_sel.fit_transform(df_raw[selected_cols].to_numpy(dtype=float)))
    df_scaled_sel = pd.DataFrame(X_model, columns=selected_cols)

    dist_diag = compute_distribution_diagnostics(df_raw, df_scaled_sel, selected_cols)
    hopkins_info = compute_hopkins_statistic(X_model, sample_size=500, n_repeats=10, seed=42)
    mahal_info = compute_mahalanobis_outliers(X_model, alpha=0.001)

    # Stage 3: Optimal K Sweep (Gap + Elbow + Silhouette + BIC)
    emit("optimal_k", 38, "Menghitung Elbow, Silhouette, Gap Statistic & GMM BIC/AIC (K=2..10)...")
    k_sweep_info = run_optimal_k_sweep(X_model, k_range=range(2, 11), seed=42)
    k_star = k_sweep_info["k_selected"]

    # Stage 4: 4-Model Clustering & Bootstrap 95% CI
    emit("clustering", 58, "Melatih & menguji stabilitas Bootstrap 4 model (K-Means, BGMM, HDBSCAN, UMAP+Leiden)...")
    models_res = run_all_models(X_model, k_star=k_star, seed=42)

    # Choose winning model maximizing Silhouette (with >=3 clusters and <=20% noise)
    candidates = []
    for mkey, mval in models_res["models_summary"].items():
        mm = mval["metrics"]
        if mm["k_active"] >= 3 and mm["noise_pct"] <= 20.0 and mm["silhouette_core"] is not None:
            candidates.append((mkey, mm["silhouette_core"]))
    # Prefer UMAP+Leiden if competitive or top silhouette
    winning_key = max(candidates, key=lambda t: t[1])[0] if candidates else "leiden"
    win_labels = models_res["labels"][winning_key]

    # Stage 5: Post-hoc Inferential Validation & Profiling
    emit("posthoc", 74, "Menjalankan PERMANOVA, Kruskal-Wallis ε², Dunn Post-Hoc BH-FDR & Profiling...")
    # Profile all behavioral features (including monetary for business richness) on winning clusters
    posthoc_res = compute_posthoc_validation(df_raw, X_model, win_labels, ALL_BEHAVIORAL_FEATURES)

    # Also store lightweight posthoc summary for all 4 models
    all_models_posthoc = {}
    for mkey in ["kmeans", "bgmm", "hdbscan", "leiden"]:
        if mkey == winning_key:
            all_models_posthoc[mkey] = posthoc_res
        else:
            all_models_posthoc[mkey] = compute_posthoc_validation(df_raw, X_model, models_res["labels"][mkey], selected_cols)

    # Stage 6: SHAP Explainability
    emit("shap", 84, "Melatih surrogate LightGBM & mengekstrak atribut SHAP per segmen...")
    shap_res = compute_shap_explainability(df_scaled_sel, win_labels, seed=42)

    # Stage 7: Big Data Scalability Benchmark
    emit("scalability", 90, "Mengukur benchmark skalabilitas DuckDB/Polars (10k -> 1,06M baris)...")
    scalability_rows = _run_scalability_benchmark(selected_cols)

    # Stage 8: 300 DPI Figures & Artifacts Serialization
    emit("visualizations", 95, "Menghasilkan 12 grafik publikasi 300 DPI & menyimpan hasil JSON/CSV...")
    figures_list = generate_all_figures(
        out_dir=FIGURES_DIR,
        df_raw=df_raw,
        df_scaled=df_scaled_sel,
        selected_cols=selected_cols,
        dist_diag=dist_diag,
        vif_info=vif_info,
        hopkins_info=hopkins_info,
        mahal_info=mahal_info,
        k_sweep_info=k_sweep_info,
        models_res=models_res,
        posthoc_res=posthoc_res,
        shap_res=shap_res,
        scalability_rows=scalability_rows,
        winning_model_key=winning_key,
    )

    # Save CSV outputs
    pd.DataFrame(posthoc_res["cluster_profiles"]).to_csv(RESULTS_DIR / "cluster_profiles.csv", index=False)
    pd.DataFrame(posthoc_res["dunn_posthoc"]).to_csv(RESULTS_DIR / "posthoc_dunn.csv", index=False)
    with (RESULTS_DIR / "scalability_benchmark.json").open("w", encoding="utf-8") as f:
        json.dump(scalability_rows, f, indent=2)

    # Save interactive scatter sample (all points up to 6000 customers) for Web Dashboard
    n_pts = len(df_raw)
    scatter_records = []
    umap_2d = models_res["umap_2d"]
    pca_2d = models_res["pca_2d"]
    for i in range(n_pts):
        scatter_records.append(
            {
                "id": str(df_raw.iloc[i]["customer_id"]),
                "ux": round(float(umap_2d[i, 0]), 4),
                "uy": round(float(umap_2d[i, 1]), 4),
                "px": round(float(pca_2d[i, 0]), 4),
                "py": round(float(pca_2d[i, 1]), 4),
                "recency_days": round(float(df_raw.iloc[i]["recency_days"]), 1),
                "frequency": int(df_raw.iloc[i]["frequency"]),
                "monetary": round(float(df_raw.iloc[i]["monetary"]), 2),
                "avg_order_value": round(float(df_raw.iloc[i]["avg_order_value"]), 2),
                "basket_entropy": round(float(df_raw.iloc[i]["basket_entropy"]), 3),
                "cancellation_rate": round(float(df_raw.iloc[i]["cancellation_rate"]), 3),
                "kmeans": int(models_res["labels"]["kmeans"][i]),
                "bgmm": int(models_res["labels"]["bgmm"][i]),
                "hdbscan": int(models_res["labels"]["hdbscan"][i]),
                "leiden": int(models_res["labels"]["leiden"][i]),
            }
        )
    with (RESULTS_DIR / "scatter_sample.json").open("w", encoding="utf-8") as f:
        json.dump({"pca_explained_var": models_res["pca_explained_var"], "points": scatter_records}, f)

    # Save predictor artifacts for live /api/predict-segment
    profile_map = {p["cluster"]: p for p in posthoc_res["cluster_profiles"]}
    with (RESULTS_DIR / "predictor_artifacts.pkl").open("wb") as f:
        pickle.dump(
            {
                "selected_cols": selected_cols,
                "pt": pt_sel,
                "rs": rs_sel,
                "surrogate_model": shap_res["surrogate_model"],
                "bgmm_model": models_res["fitted_artifacts"]["bgmm_model"],
                "profile_map": profile_map,
                "winning_model_key": winning_key,
            },
            f,
        )

    total_elapsed = round(time.perf_counter() - t_all, 2)
    summary = {
        "pipeline_total_seconds": total_elapsed,
        "ingestion": ingestion_stats,
        "all_features": ALL_BEHAVIORAL_FEATURES,
        "selected_features": selected_cols,
        "distribution_diagnostics": dist_diag,
        "vif_and_adequacy": vif_info,
        "hopkins": hopkins_info,
        "mahalanobis": {k: v for k, v in mahal_info.items() if not k.startswith("qq_")},
        "mahalanobis_qq": {
            "qq_theoretical": mahal_info["qq_theoretical"],
            "qq_observed": mahal_info["qq_observed"],
            "chi2_critical": mahal_info["chi2_critical"],
        },
        "optimal_k": k_sweep_info,
        "models": models_res["models_summary"],
        "winning_model_key": winning_key,
        "posthoc_winning": posthoc_res,
        "posthoc_by_model_profiles": {k: v["cluster_profiles"] for k, v in all_models_posthoc.items()},
        "shap": {
            "cv_f1_weighted": shap_res["cv_f1_weighted"],
            "global_importance": shap_res["global_importance"],
            "per_cluster": shap_res["per_cluster"],
        },
        "scalability_benchmark": scalability_rows,
        "figures": figures_list,
    }
    with (RESULTS_DIR / "metrics_summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    emit("done", 100, f"Pipeline selesai dalam {total_elapsed:.2f}s. Model terbaik: {winning_key}")
    return summary


if __name__ == "__main__":
    run_full_pipeline()
