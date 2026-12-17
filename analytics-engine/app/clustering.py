"""4-Paradigm Clustering Pipeline: Mini-Batch K-Means, Bayesian GMM, HDBSCAN, and UMAP + Leiden."""
from __future__ import annotations

import time
import tracemalloc
from typing import Any

import hdbscan
import igraph as ig
import leidenalg
import lightgbm as lgb
import numpy as np
import pandas as pd
import psutil
import shap
import umap
from sklearn.cluster import MiniBatchKMeans
from sklearn.metrics import (
    adjusted_rand_score,
    calinski_harabasz_score,
    davies_bouldin_score,
    f1_score,
    silhouette_samples,
    silhouette_score,
)
from sklearn.mixture import BayesianGaussianMixture, GaussianMixture
from sklearn.model_selection import StratifiedKFold

from app.stats_tests import compute_gap_statistic


def _measure_fit(fn):
    """Measure wall-clock seconds and peak Python heap allocation delta (MiB)."""
    proc = psutil.Process()
    rss_before = proc.memory_info().rss / (1024 * 1024)
    tracemalloc.start()
    t0 = time.perf_counter()
    res = fn()
    elapsed = time.perf_counter() - t0
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    rss_after = proc.memory_info().rss / (1024 * 1024)
    return res, round(elapsed, 4), round(peak_bytes / (1024 * 1024), 2), round(max(rss_before, rss_after), 2)


def _safe_metrics(X: np.ndarray, labels: np.ndarray) -> dict[str, Any]:
    """Compute Silhouette, Calinski-Harabasz (Pseudo-F), and Davies-Bouldin safely handling noise (-1)."""
    n_total = len(labels)
    noise_count = int(np.sum(labels < 0))
    noise_pct = round(noise_count / n_total * 100.0, 2)

    core_mask = labels >= 0
    X_core = X[core_mask]
    y_core = labels[core_mask]
    uniq_core = np.unique(y_core)
    k_active = len(uniq_core)

    if k_active < 2 or len(y_core) <= k_active:
        return {
            "k_active": int(k_active),
            "noise_count": noise_count,
            "noise_pct": noise_pct,
            "silhouette_core": None,
            "calinski_harabasz_core": None,
            "davies_bouldin_core": None,
            "silhouette_all": None,
        }

    sil_core = float(silhouette_score(X_core, y_core, sample_size=min(4000, len(y_core)), random_state=42))
    ch_core = float(calinski_harabasz_score(X_core, y_core))
    db_core = float(davies_bouldin_score(X_core, y_core))

    if noise_count > 0 and len(np.unique(labels)) >= 2:
        sil_all = float(silhouette_score(X, labels, sample_size=min(4000, len(labels)), random_state=42))
    else:
        sil_all = sil_core

    return {
        "k_active": int(k_active),
        "noise_count": noise_count,
        "noise_pct": noise_pct,
        "silhouette_core": round(sil_core, 4),
        "calinski_harabasz_core": round(ch_core, 2),
        "davies_bouldin_core": round(db_core, 4),
        "silhouette_all": round(sil_all, 4),
    }


def run_optimal_k_sweep(X: np.ndarray, k_range: range = range(2, 11), seed: int = 42) -> dict[str, Any]:
    """Sweep K=2..10 across WCSS, Silhouette, Calinski-Harabasz, Davies-Bouldin, Gap Statistic, and GMM BIC/AIC."""
    gap_rows = compute_gap_statistic(X, k_range=k_range, n_refs=12, seed=seed)
    gap_map = {r["k"]: r for r in gap_rows}

    k_sweep: list[dict[str, Any]] = []
    bic_curves: dict[str, list[dict[str, Any]]] = {cov: [] for cov in ["full", "diag", "tied", "spherical"]}

    for k in k_range:
        km = MiniBatchKMeans(n_clusters=k, batch_size=512, n_init=10, random_state=seed)
        lbl = km.fit_predict(X)
        sil = float(silhouette_score(X, lbl, sample_size=min(4000, len(X)), random_state=seed))
        ch = float(calinski_harabasz_score(X, lbl))
        db = float(davies_bouldin_score(X, lbl))
        g = gap_map[k]
        k_sweep.append(
            {
                "k": int(k),
                "wcss": g["wcss"],
                "silhouette": round(sil, 4),
                "calinski_harabasz": round(ch, 2),
                "davies_bouldin": round(db, 4),
                "gap": g["gap"],
                "s_k": g["s_k"],
            }
        )

        for cov in ["full", "diag", "tied", "spherical"]:
            gmm = GaussianMixture(n_components=k, covariance_type=cov, n_init=3, random_state=seed)
            gmm.fit(X)
            bic_curves[cov].append(
                {
                    "k": int(k),
                    "bic": round(float(gmm.bic(X)), 2),
                    "aic": round(float(gmm.aic(X)), 2),
                    "log_likelihood": round(float(gmm.score(X) * len(X)), 2),
                }
            )

    # Determine statistically recommended K* (prefer K >= 3 maximizing Silhouette within [3..6] & Gap rule)
    candidates = [r for r in k_sweep if 3 <= r["k"] <= 6]
    best_sil_row = max(candidates, key=lambda r: r["silhouette"])
    k_star = int(best_sil_row["k"])

    # Also compute Tibshirani Gap criterion K (smallest k where Gap(k) >= Gap(k+1) - s_{k+1})
    k_gap = k_sweep[-1]["k"]
    for idx in range(len(k_sweep) - 1):
        if k_sweep[idx]["gap"] >= k_sweep[idx + 1]["gap"] - k_sweep[idx + 1]["s_k"]:
            k_gap = k_sweep[idx]["k"]
            break

    # Lowest BIC for full covariance
    best_bic_row = min(bic_curves["full"], key=lambda r: r["bic"])

    return {
        "k_sweep": k_sweep,
        "gmm_bic_curves": bic_curves,
        "k_optimal_silhouette": k_star,
        "k_optimal_gap": int(k_gap),
        "k_optimal_gmm_bic": int(best_bic_row["k"]),
        "k_selected": k_star,
    }


def _bootstrap_stability(
    X: np.ndarray,
    base_labels: np.ndarray,
    fit_fn,
    n_boot: int = 20,
    frac: float = 0.80,
    seed: int = 42,
) -> dict[str, Any]:
    """Bootstrap resampling to compute 95% CIs for Silhouette, Pseudo-F, DBI, and ARI stability."""
    rng = np.random.default_rng(seed)
    n = len(X)
    m = int(n * frac)

    sil_vals, ch_vals, db_vals, ari_vals = [], [], [], []
    for _ in range(n_boot):
        idx = rng.choice(n, size=m, replace=False)
        X_b = X[idx]
        lbl_b = fit_fn(X_b)
        core = lbl_b >= 0
        if np.sum(core) < 10 or len(np.unique(lbl_b[core])) < 2:
            continue
        Xc, yc = X_b[core], lbl_b[core]
        sil_vals.append(float(silhouette_score(Xc, yc, sample_size=min(3000, len(yc)), random_state=seed)))
        ch_vals.append(float(calinski_harabasz_score(Xc, yc)))
        db_vals.append(float(davies_bouldin_score(Xc, yc)))
        ari_vals.append(float(adjusted_rand_score(base_labels[idx], lbl_b)))

    def _ci(vals: list[float], dec: int = 4) -> dict[str, float | None]:
        if not vals:
            return {"mean": None, "ci_low": None, "ci_high": None, "sd": None}
        return {
            "mean": round(float(np.mean(vals)), dec),
            "ci_low": round(float(np.percentile(vals, 2.5)), dec),
            "ci_high": round(float(np.percentile(vals, 97.5)), dec),
            "sd": round(float(np.std(vals, ddof=1)), dec),
        }

    return {
        "n_boot": len(ari_vals),
        "silhouette": _ci(sil_vals, 4),
        "calinski_harabasz": _ci(ch_vals, 2),
        "davies_bouldin": _ci(db_vals, 4),
        "ari_stability": _ci(ari_vals, 4),
    }


def _relabel_by_size(labels: np.ndarray) -> np.ndarray:
    """Relabel non-noise clusters 0..K-1 in descending size order for deterministic readability."""
    out = labels.copy()
    mask = labels >= 0
    uniq, counts = np.unique(labels[mask], return_counts=True)
    order = uniq[np.argsort(-counts)]
    mapping = {old: new for new, old in enumerate(order)}
    for old, new in mapping.items():
        out[labels == old] = new
    return out


def run_all_models(X: np.ndarray, k_star: int, seed: int = 42) -> dict[str, Any]:
    """Train, tune, benchmark, and bootstrap-validate all 4 clustering models + UMAP 2D manifold."""
    # 1. Mini-Batch K-Means (Baseline Big Data)
    def _fit_kmeans():
        km = MiniBatchKMeans(n_clusters=k_star, batch_size=512, n_init=10, random_state=seed)
        return km, km.fit_predict(X)

    (km_model, km_labels_raw), km_sec, km_heap, km_rss = _measure_fit(_fit_kmeans)
    km_labels = _relabel_by_size(km_labels_raw)
    km_metrics = _safe_metrics(X, km_labels)
    km_boot = _bootstrap_stability(
        X, km_labels, lambda Xb: MiniBatchKMeans(n_clusters=k_star, batch_size=512, n_init=5, random_state=seed).fit_predict(Xb), n_boot=20, seed=seed
    )

    # 2. Bayesian Gaussian Mixture Model (Probabilistic Statistical)
    def _fit_bgmm():
        bgmm = BayesianGaussianMixture(
            n_components=max(k_star + 2, 7),
            covariance_type="full",
            weight_concentration_prior_type="dirichlet_process",
            weight_concentration_prior=0.1,
            max_iter=400,
            n_init=3,
            random_state=seed,
        )
        raw_lbl = bgmm.fit_predict(X)
        probs = bgmm.predict_proba(X)
        return bgmm, raw_lbl, probs

    (bgmm_model, bgmm_raw_lbl, bgmm_probs), bgmm_sec, bgmm_heap, bgmm_rss = _measure_fit(_fit_bgmm)
    # Collapse tiny components (<1% weight) or re-index active clusters
    active_weights = bgmm_model.weights_
    active_comps = int(np.sum(active_weights > 0.01))
    bgmm_labels = _relabel_by_size(bgmm_raw_lbl)
    bgmm_metrics = _safe_metrics(X, bgmm_labels)
    # Posterior assignment entropy (lower = sharper statistical certainty)
    entropy_arr = -np.sum(bgmm_probs * np.log(np.clip(bgmm_probs, 1e-12, 1.0)), axis=1)
    # Reference GMM for exact BIC/AIC at K=bgmm_metrics['k_active']
    gmm_ref = GaussianMixture(n_components=max(2, bgmm_metrics["k_active"]), covariance_type="full", n_init=3, random_state=seed).fit(X)
    bgmm_metrics.update(
        {
            "active_dp_components": active_comps,
            "mean_posterior_entropy": round(float(np.mean(entropy_arr)), 4),
            "gmm_ref_bic": round(float(gmm_ref.bic(X)), 2),
            "gmm_ref_aic": round(float(gmm_ref.aic(X)), 2),
            "gmm_ref_log_likelihood": round(float(gmm_ref.score(X) * len(X)), 2),
        }
    )
    bgmm_boot = _bootstrap_stability(
        X,
        bgmm_labels,
        lambda Xb: BayesianGaussianMixture(
            n_components=max(k_star + 2, 7), covariance_type="full", weight_concentration_prior=0.1, max_iter=250, n_init=1, random_state=seed
        ).fit_predict(Xb),
        n_boot=15,
        seed=seed,
    )

    # 3. HDBSCAN (Modern Density-Based)
    # Tune min_cluster_size & min_samples to avoid degenerate 1-cluster or excessive noise
    hdb_candidates: list[dict[str, Any]] = []
    for mcs in [40, 60, 85, 120]:
        for ms in [8, 15, 25]:
            cl = hdbscan.HDBSCAN(min_cluster_size=mcs, min_samples=ms, metric="euclidean", gen_min_span_tree=True)
            lbl = cl.fit_predict(X)
            m = _safe_metrics(X, lbl)
            if m["k_active"] >= 3 and m["noise_pct"] <= 35.0 and m["silhouette_core"] is not None:
                score = m["silhouette_core"] - 0.005 * m["noise_pct"]
                hdb_candidates.append(
                    {
                        "mcs": mcs,
                        "ms": ms,
                        "score": score,
                        "dbcv": round(float(cl.relative_validity_), 4),
                        "metrics": m,
                    }
                )
    if hdb_candidates:
        best_hdb = max(hdb_candidates, key=lambda c: c["score"])
        best_mcs, best_ms = best_hdb["mcs"], best_hdb["ms"]
    else:
        best_mcs, best_ms = 50, 10

    def _fit_hdb():
        cl = hdbscan.HDBSCAN(min_cluster_size=best_mcs, min_samples=best_ms, metric="euclidean", gen_min_span_tree=True)
        lbl = cl.fit_predict(X)
        return cl, lbl

    (hdb_model, hdb_raw_lbl), hdb_sec, hdb_heap, hdb_rss = _measure_fit(_fit_hdb)
    hdb_labels = _relabel_by_size(hdb_raw_lbl)
    hdb_metrics = _safe_metrics(X, hdb_labels)
    hdb_metrics["min_cluster_size"] = int(best_mcs)
    hdb_metrics["min_samples"] = int(best_ms)
    hdb_metrics["dbcv"] = round(float(hdb_model.relative_validity_), 4)
    hdb_boot = _bootstrap_stability(
        X,
        hdb_labels,
        lambda Xb: hdbscan.HDBSCAN(min_cluster_size=max(20, int(best_mcs * 0.8)), min_samples=best_ms).fit_predict(Xb),
        n_boot=15,
        seed=seed,
    )

    # 4. UMAP + Leiden Graph Clustering (SOTA 2024-2026)
    def _fit_umap_leiden():
        reducer = umap.UMAP(
            n_neighbors=30,
            min_dist=0.0,
            n_components=2,
            metric="euclidean",
            random_state=seed,
        )
        emb = reducer.fit_transform(X)
        adj = reducer.graph_.tocoo()
        # Keep upper triangle to form undirected weighted graph
        mask = adj.row < adj.col
        edges = list(zip(adj.row[mask].tolist(), adj.col[mask].tolist()))
        weights = adj.data[mask].tolist()
        g = ig.Graph(n=len(X), edges=edges, directed=False)
        g.es["weight"] = weights
        return reducer, emb, g

    (umap_reducer, umap_emb, igraph_obj), umap_sec, umap_heap, umap_rss = _measure_fit(_fit_umap_leiden)

    # Sweep Leiden resolution parameter for optimal modularity + Silhouette + practical K (4..7)
    leiden_sweep: list[dict[str, Any]] = []
    for res in [0.10, 0.15, 0.25, 0.35, 0.50, 0.75]:
        part = leidenalg.find_partition(
            igraph_obj,
            leidenalg.RBConfigurationVertexPartition,
            weights="weight",
            resolution_parameter=res,
            seed=seed,
        )
        lbl = np.array(part.membership, dtype=int)
        m = _safe_metrics(X, lbl)
        modularity = float(igraph_obj.modularity(part.membership, weights="weight"))
        leiden_sweep.append(
            {
                "resolution": res,
                "k": m["k_active"],
                "modularity": round(modularity, 4),
                "silhouette": m["silhouette_core"],
                "calinski_harabasz": m["calinski_harabasz_core"],
                "davies_bouldin": m["davies_bouldin_core"],
            }
        )

    valid_leiden = [r for r in leiden_sweep if 3 <= r["k"] <= 7 and r["silhouette"] is not None]
    if not valid_leiden:
        valid_leiden = [r for r in leiden_sweep if r["k"] >= 2 and r["silhouette"] is not None]
    # Balance modularity and silhouette
    best_leiden_cfg = max(valid_leiden, key=lambda r: (r["silhouette"] or 0.0) + 0.35 * r["modularity"])
    best_res = float(best_leiden_cfg["resolution"])

    def _run_leiden_best():
        part = leidenalg.find_partition(
            igraph_obj,
            leidenalg.RBConfigurationVertexPartition,
            weights="weight",
            resolution_parameter=best_res,
            seed=seed,
        )
        return part, np.array(part.membership, dtype=int)

    (leiden_part, leiden_raw_lbl), l_sec, l_heap, l_rss = _measure_fit(_run_leiden_best)
    leiden_labels = _relabel_by_size(leiden_raw_lbl)
    leiden_metrics = _safe_metrics(X, leiden_labels)
    leiden_metrics["resolution"] = best_res
    leiden_metrics["modularity"] = round(float(igraph_obj.modularity(leiden_part.membership, weights="weight")), 4)

    def _boot_umap_leiden(Xb: np.ndarray) -> np.ndarray:
        red = umap.UMAP(n_neighbors=30, min_dist=0.0, n_components=2, random_state=seed)
        red.fit(Xb)
        adj = red.graph_.tocoo()
        msk = adj.row < adj.col
        g_b = ig.Graph(n=len(Xb), edges=list(zip(adj.row[msk].tolist(), adj.col[msk].tolist())), directed=False)
        g_b.es["weight"] = adj.data[msk].tolist()
        p_b = leidenalg.find_partition(
            g_b, leidenalg.RBConfigurationVertexPartition, weights="weight", resolution_parameter=best_res, seed=seed
        )
        return np.array(p_b.membership, dtype=int)

    leiden_boot = _bootstrap_stability(X, leiden_labels, _boot_umap_leiden, n_boot=10, seed=seed)

    # Also compute 2D PCA projection for reference
    from sklearn.decomposition import PCA

    pca2 = PCA(n_components=2, random_state=seed)
    pca_emb = pca2.fit_transform(X)

    # Build silhouette sample arrays for plotting
    sil_samples = {}
    for name, lbl in [
        ("kmeans", km_labels),
        ("bgmm", bgmm_labels),
        ("hdbscan", hdb_labels),
        ("leiden", leiden_labels),
    ]:
        core = lbl >= 0
        if np.sum(core) > 10 and len(np.unique(lbl[core])) >= 2:
            sv = silhouette_samples(X[core], lbl[core])
            sil_samples[name] = (sv, lbl[core])
        else:
            sil_samples[name] = (np.array([]), np.array([]))

    models_summary = {
        "kmeans": {
            "name": "Mini-Batch K-Means",
            "paradigm": "Partitional / Centroid (Big Data Baseline)",
            "runtime_sec": km_sec,
            "peak_heap_mib": km_heap,
            "rss_mib": km_rss,
            "metrics": km_metrics,
            "bootstrap_95ci": km_boot,
        },
        "bgmm": {
            "name": "Bayesian GMM (Dirichlet Process)",
            "paradigm": "Probabilistic Statistical Mixture",
            "runtime_sec": bgmm_sec,
            "peak_heap_mib": bgmm_heap,
            "rss_mib": bgmm_rss,
            "metrics": bgmm_metrics,
            "bootstrap_95ci": bgmm_boot,
        },
        "hdbscan": {
            "name": "HDBSCAN",
            "paradigm": "Modern Hierarchical Density-Based",
            "runtime_sec": hdb_sec,
            "peak_heap_mib": hdb_heap,
            "rss_mib": hdb_rss,
            "metrics": hdb_metrics,
            "bootstrap_95ci": hdb_boot,
        },
        "leiden": {
            "name": "UMAP + Leiden Graph Clustering",
            "paradigm": "SOTA Manifold + Graph Modularity (2024–2026)",
            "runtime_sec": round(umap_sec + l_sec, 4),
            "peak_heap_mib": round(max(umap_heap, l_heap), 2),
            "rss_mib": round(max(umap_rss, l_rss), 2),
            "metrics": leiden_metrics,
            "bootstrap_95ci": leiden_boot,
            "resolution_sweep": leiden_sweep,
        },
    }

    return {
        "models_summary": models_summary,
        "labels": {
            "kmeans": km_labels,
            "bgmm": bgmm_labels,
            "hdbscan": hdb_labels,
            "leiden": leiden_labels,
        },
        "bgmm_probs": bgmm_probs,
        "umap_2d": umap_emb,
        "pca_2d": pca_emb,
        "pca_explained_var": [round(float(v * 100.0), 2) for v in pca2.explained_variance_ratio_],
        "silhouette_samples": sil_samples,
        "fitted_artifacts": {
            "bgmm_model": bgmm_model,
            "km_model": km_model,
        },
    }


def compute_shap_explainability(
    X_df: pd.DataFrame,
    labels: np.ndarray,
    seed: int = 42,
) -> dict[str, Any]:
    """Train surrogate LightGBM to predict cluster assignments and extract SHAP importances."""
    mask = labels >= 0
    X_c = X_df.loc[mask].reset_index(drop=True)
    y_c = labels[mask]
    uniq = sorted(np.unique(y_c).tolist())
    if len(uniq) < 2:
        return {"cv_f1_weighted": 0.0, "global_importance": [], "per_cluster": {}}

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    oof_preds = np.zeros_like(y_c)
    for tr_idx, va_idx in skf.split(X_c, y_c):
        clf = lgb.LGBMClassifier(
            n_estimators=120,
            learning_rate=0.08,
            num_leaves=31,
            random_state=seed,
            verbose=-1,
            n_jobs=2,
        )
        clf.fit(X_c.iloc[tr_idx], y_c[tr_idx])
        oof_preds[va_idx] = clf.predict(X_c.iloc[va_idx])

    cv_f1 = float(f1_score(y_c, oof_preds, average="weighted"))

    full_clf = lgb.LGBMClassifier(
        n_estimators=150,
        learning_rate=0.08,
        num_leaves=31,
        random_state=seed,
        verbose=-1,
        n_jobs=2,
    )
    full_clf.fit(X_c, y_c)

    # Subsample up to 1500 rows for fast exact TreeExplainer
    rng = np.random.default_rng(seed)
    if len(X_c) > 1500:
        sub_idx = rng.choice(len(X_c), size=1500, replace=False)
        X_shap = X_c.iloc[sub_idx]
    else:
        X_shap = X_c

    explainer = shap.TreeExplainer(full_clf)
    shap_vals = explainer.shap_values(X_shap)

    # Normalize shape across shap versions: list of (N, P) or ndarray (N, P, C)
    if isinstance(shap_vals, list):
        sv_list = [np.abs(s) for s in shap_vals]
    elif shap_vals.ndim == 3:
        sv_list = [np.abs(shap_vals[:, :, c]) for c in range(shap_vals.shape[2])]
    else:
        sv_list = [np.abs(shap_vals)]

    features = list(X_c.columns)
    per_cluster: dict[str, dict[str, float]] = {}
    global_mean = np.zeros(len(features), dtype=float)
    for c_idx, sv_c in enumerate(sv_list):
        mean_c = np.mean(sv_c, axis=0)
        global_mean += mean_c / len(sv_list)
        per_cluster[str(uniq[c_idx])] = {feat: round(float(val), 4) for feat, val in zip(features, mean_c)}

    global_imp = sorted(
        [{"feature": feat, "mean_abs_shap": round(float(val), 4)} for feat, val in zip(features, global_mean)],
        key=lambda r: r["mean_abs_shap"],
        reverse=True,
    )

    return {
        "cv_f1_weighted": round(cv_f1, 4),
        "global_importance": global_imp,
        "per_cluster": per_cluster,
        "surrogate_model": full_clf,
    }
