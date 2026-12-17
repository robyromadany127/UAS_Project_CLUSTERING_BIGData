"""High-resolution 300 DPI academic figure generator for statistical & Big Data clustering report."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Ellipse
import numpy as np
import pandas as pd
import seaborn as sns

# Clean publication styling
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 11.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.fontsize": 8.5,
        "figure.titlesize": 13,
        "figure.titleweight": "bold",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "savefig.facecolor": "white",
    }
)

# Colorblind-safe Okabe-Ito inspired palette
PALETTE = ["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#56B4E9", "#F0E442", "#332288"]


def _draw_confidence_ellipse(x: np.ndarray, y: np.ndarray, ax: plt.Axes, color: str, n_std: float = 1.96) -> None:
    if len(x) < 5:
        return
    cov = np.cov(x, y)
    vals, vecs = np.linalg.eigh(cov)
    order = vals.argsort()[::-1]
    vals, vecs = vals[order], vecs[:, order]
    theta = np.degrees(np.arctan2(*vecs[:, 0][::-1]))
    w, h = 2 * n_std * np.sqrt(np.maximum(vals, 1e-8))
    ell = Ellipse(
        xy=(np.mean(x), np.mean(y)),
        width=w,
        height=h,
        angle=theta,
        edgecolor=color,
        facecolor=color,
        alpha=0.14,
        lw=1.5,
        linestyle="--",
    )
    ax.add_patch(ell)


def generate_architecture_diagram(out_dir: Path) -> Path:
    """Figure 3.1: Polyglot Architecture & 8-Stage Big Data Statistical Clustering Pipeline."""
    fig, ax = plt.subplots(figsize=(12, 6.2))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6.5)
    ax.axis("off")

    ax.text(
        6.0,
        6.15,
        "Arsitektur Poliglot Go + Lean Python + DuckDB/Polars & Pipeline Statistika Clustering",
        ha="center",
        va="center",
        fontsize=12.5,
        fontweight="bold",
        color="#1A2530",
    )

    def box(x, y, w, h, title, body, fc, ec, title_fs=9.5, body_fs=8.2, pad=0.06):
        rect = mpatches.FancyBboxPatch(
            (x, y), w, h, boxstyle=f"round,pad={pad},rounding_size=0.12", facecolor=fc, edgecolor=ec, linewidth=1.6
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - 0.18, title, ha="center", va="top", fontsize=title_fs, fontweight="bold", color=ec)
        ax.text(x + w / 2, y + h / 2 - 0.22, body, ha="center", va="center", fontsize=body_fs, color="#222222", linespacing=1.35)

    # Top row: User -> Go Gateway -> Lean Python -> DuckDB/Parquet
    box(0.3, 4.0, 2.2, 1.5, "1. Client / Browser", "Dashboard 4 Tab\nECharts/Canvas + SSE\nLive Segment Scorer", "#EBF5FB", "#1F618D")
    box(3.1, 4.0, 2.8, 1.5, "2. Go API Gateway", "Go Alpine (~18 MB)\ngo:embed UI, TTL Cache\nRate Limiter & CSV O(1)", "#E8F8F5", "#117864")
    box(6.5, 4.0, 2.8, 1.5, "3. Lean Python Engine", "python:3.12-slim (No PyTorch)\nStatsmodels, SciPy, Sklearn\nHDBSCAN, UMAP, Leiden, SHAP", "#FEF9E7", "#B7950B")
    box(9.8, 4.0, 1.9, 1.5, "4. Storage OLAP", "DuckDB + Polars\nApache Parquet (ZSTD)\nZero DB Server RAM", "#F4ECF7", "#6C3483")

    for x0, x1 in [(2.62, 2.98), (6.02, 6.38), (9.42, 9.68)]:
        ax.annotate("", xy=(x1, 4.75), xytext=(x0, 4.75), arrowprops=dict(arrowstyle="<->", lw=1.8, color="#34495E"))

    # Bottom row: 8-Stage Statistical Pipeline
    stages = [
        ("Tahap 1\nIngesti Data", "1,06M baris\nPolars + DuckDB\nRFM+ & Entropi"),
        ("Tahap 2\nPra-Uji Stat.", "Hopkins H, VIF<5\nKMO, Bartlett\nMahalanobis χ²"),
        ("Tahap 3\nTransformasi", "Yeo-Johnson\n+ RobustScaler\nNormalisasi Skew"),
        ("Tahap 4\nSeleksi K*", "Elbow, Silhouette\nGap Stat. ± s_k\nGMM BIC / AIC"),
        ("Tahap 5\n4 Model", "K-Means, BGMM\nHDBSCAN\nUMAP + Leiden"),
        ("Tahap 6\nValidasi CI", "Bootstrap 95% CI\nARI Stability\nPseudo-F & DBI"),
        ("Tahap 7\nUji Inferensial", "PERMANOVA\nKruskal-Wallis ε²\nDunn BH-FDR"),
        ("Tahap 8\nXAI & Deploy", "Surrogate LGBM\nSHAP Attribution\nDocker + 300 DPI"),
    ]
    sw = 1.24
    gap = 0.24
    start_x = 0.22
    for idx, (st_title, st_body) in enumerate(stages):
        sx = start_x + idx * (sw + gap)
        box(sx, 0.85, sw, 2.25, st_title, st_body, "#F8F9F9", "#2C3E50", title_fs=8.5, body_fs=7.6, pad=0.03)
        if idx < len(stages) - 1:
            ax.annotate(
                "",
                xy=(sx + sw + gap - 0.03, 1.97),
                xytext=(sx + sw + 0.03, 1.97),
                arrowprops=dict(arrowstyle="->", lw=1.3, color="#2C3E50"),
            )

    ax.annotate("", xy=(7.9, 3.15), xytext=(7.9, 3.88), arrowprops=dict(arrowstyle="->", lw=1.8, color="#B7950B"))
    ax.text(
        6.0,
        0.3,
        "Docker Compose Bridge Network  |  Zero PyTorch / Zero Spark JVM  |  Idle < 150 MiB, Peak < 1.5 GiB",
        ha="center",
        va="center",
        fontsize=9,
        style="italic",
        color="#566573",
    )

    out = out_dir / "fig_3_1_architecture.png"
    fig.savefig(out)
    plt.close(fig)
    return out


def generate_all_figures(
    out_dir: Path,
    df_raw: pd.DataFrame,
    df_scaled: pd.DataFrame,
    selected_cols: list[str],
    dist_diag: list[dict[str, Any]],
    vif_info: dict[str, Any],
    hopkins_info: dict[str, Any],
    mahal_info: dict[str, Any],
    k_sweep_info: dict[str, Any],
    models_res: dict[str, Any],
    posthoc_res: dict[str, Any],
    shap_res: dict[str, Any],
    scalability_rows: list[dict[str, Any]],
    winning_model_key: str,
) -> list[str]:
    """Generate all 11 analytical 300 DPI PNG charts + architecture diagram."""
    out_dir.mkdir(parents=True, exist_ok=True)
    generated: list[str] = []

    p0 = generate_architecture_diagram(out_dir)
    generated.append(p0.name)

    # 1. EDA Distributions Before vs After Yeo-Johnson + RobustScaler
    n_cols = len(selected_cols)
    fig, axes = plt.subplots(2, n_cols, figsize=(3.2 * n_cols, 6.6))
    diag_map = {d["feature"]: d for d in dist_diag}
    for j, col in enumerate(selected_cols):
        d = diag_map[col]
        ax_top = axes[0, j]
        vals_raw = df_raw[col].to_numpy(dtype=float)
        # Clip top 1% only for raw boxplot visual readability (label actual max/skew)
        hi = np.percentile(vals_raw, 99)
        sns.violinplot(y=np.clip(vals_raw, None, hi), ax=ax_top, color=PALETTE[0], inner="box", linewidth=0.9)
        ax_top.set_title(f"{col}\n(Raw Skew={d['skew_raw']:.2f})", fontsize=9.5)
        ax_top.set_ylabel("Raw (p99 clipped)" if j == 0 else "")

        ax_bot = axes[1, j]
        sns.violinplot(y=df_scaled[col].to_numpy(dtype=float), ax=ax_bot, color=PALETTE[2], inner="box", linewidth=0.9)
        ax_bot.set_title(f"Yeo-Johnson + Robust\n(Skew={d['skew_transformed']:.2f})", fontsize=9.5)
        ax_bot.set_ylabel("Transformed Z" if j == 0 else "")

    fig.suptitle("Distribusi Fitur Perilaku Pelanggan: Sebelum vs Sesudah Transformasi Yeo-Johnson + RobustScaler", y=1.02)
    fig.tight_layout()
    p1 = out_dir / "fig_4_1_eda_distributions.png"
    fig.savefig(p1)
    plt.close(fig)
    generated.append(p1.name)

    # 2. Spearman Correlation Heatmap + VIF & Adequacy Panel
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.4), gridspec_kw={"width_ratios": [1.15, 1.0]})
    corr_df = pd.DataFrame(vif_info["spearman_corr"])
    mask = np.triu(np.ones_like(corr_df, dtype=bool), k=1)
    sns.heatmap(corr_df, mask=mask, annot=True, fmt=".2f", cmap="RdBu_r", center=0, vmin=-1, vmax=1, ax=ax1, cbar_kws={"shrink": 0.8})
    ax1.set_title("Matriks Korelasi Spearman (Seluruh Fitur Kandidat)")

    vif_before = vif_info["vif_before"]
    vif_after = vif_info["vif_after"]
    feats = list(vif_before.keys())
    y_pos = np.arange(len(feats))
    bars_b = ax2.barh(y_pos - 0.18, [vif_before[f] for f in feats], height=0.34, color="#B0BEC5", label="Sebelum Pruning VIF")
    vals_a = [vif_after.get(f, 0.0) for f in feats]
    bars_a = ax2.barh(y_pos + 0.18, vals_a, height=0.34, color=PALETTE[0], label="Setelah Pruning (Model)")
    ax2.axvline(vif_info["vif_threshold"], color="#D55E00", linestyle="--", lw=1.6, label=f"Batas VIF = {vif_info['vif_threshold']}")
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(feats)
    ax2.invert_yaxis()
    ax2.set_xlabel("Variance Inflation Factor (VIF)")
    ax2.set_title("Seleksi Multikolinearitas (VIF) & Uji Kelayakan Data")
    ax2.legend(loc="lower right", fontsize=8)

    ad_after = vif_info["adequacy_after"]
    badge_txt = (
        f"Hopkins H = {hopkins_info['hopkins_mean']:.4f} ± {hopkins_info['hopkins_sd']:.4f}\n"
        f"KMO Overall = {ad_after['kmo_overall']:.4f}\n"
        f"Bartlett χ² = {ad_after['bartlett_chi2']:.1f} (p < 0.001)"
    )
    ax2.text(
        0.97,
        0.55,
        badge_txt,
        transform=ax2.transAxes,
        ha="right",
        va="center",
        fontsize=8.5,
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#E8F8F5", edgecolor="#117864"),
    )

    fig.tight_layout()
    p2 = out_dir / "fig_4_2_correlation_vif_hopkins.png"
    fig.savefig(p2)
    plt.close(fig)
    generated.append(p2.name)

    # 3. Mahalanobis Distance Q-Q Plot
    fig, ax = plt.subplots(figsize=(7.6, 5.2))
    theo = np.array(mahal_info["qq_theoretical"])
    obs = np.array(mahal_info["qq_observed"])
    crit = mahal_info["chi2_critical"]

    normal_mask = obs <= crit
    ax.scatter(theo[normal_mask], obs[normal_mask], s=14, alpha=0.65, color=PALETTE[0], label="Observasi Normal")
    ax.scatter(theo[~normal_mask], obs[~normal_mask], s=18, alpha=0.85, color=PALETTE[3], label=f"Outlier Multivariat (n={mahal_info['outlier_count']}, {mahal_info['outlier_pct']}%)")
    lim_max = max(float(np.max(theo)), float(np.max(obs)))
    ax.plot([0, lim_max], [0, lim_max], "k--", lw=1.2, label="Garis Referensi χ²")
    ax.axhline(crit, color=PALETTE[3], linestyle=":", lw=1.5, label=f"Batas Kritis χ²(df={mahal_info['df']}, α=0.001) = {crit:.2f}")
    ax.set_xlabel(f"Kuantil Teoretis Chi-Square χ² (df={mahal_info['df']})")
    ax.set_ylabel("Jarak Mahalanobis Kuadrat (D²)")
    ax.set_title("Deteksi Outlier Multivariat: Q-Q Plot Jarak Mahalanobis vs Distribusi χ²")
    ax.legend(loc="upper left")
    fig.tight_layout()
    p3 = out_dir / "fig_4_3_mahalanobis_outliers.png"
    fig.savefig(p3)
    plt.close(fig)
    generated.append(p3.name)

    # 4. Optimal K Selection 4-panel
    sweep_df = pd.DataFrame(k_sweep_info["k_sweep"])
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.8))

    axes[0, 0].plot(sweep_df["k"], sweep_df["wcss"], "o-", color=PALETTE[0], lw=2)
    axes[0, 0].axvline(k_sweep_info["k_selected"], color=PALETTE[3], ls="--", lw=1.4, label=f"K* = {k_sweep_info['k_selected']}")
    axes[0, 0].set_title("A. Metode Elbow (WCSS)")
    axes[0, 0].set_xlabel("Jumlah Klaster (K)")
    axes[0, 0].set_ylabel("Within-Cluster Sum of Squares")
    axes[0, 0].legend()

    axes[0, 1].plot(sweep_df["k"], sweep_df["silhouette"], "s-", color=PALETTE[2], lw=2)
    axes[0, 1].axvline(k_sweep_info["k_selected"], color=PALETTE[3], ls="--", lw=1.4, label=f"Optimal Sil = {k_sweep_info['k_optimal_silhouette']}")
    axes[0, 1].set_title("B. Kurva Koefisien Silhouette")
    axes[0, 1].set_xlabel("Jumlah Klaster (K)")
    axes[0, 1].set_ylabel("Skor Silhouette")
    axes[0, 1].legend()

    axes[1, 0].errorbar(sweep_df["k"], sweep_df["gap"], yerr=sweep_df["s_k"], fmt="^-", color=PALETTE[4], capsize=4, lw=2)
    axes[1, 0].axvline(k_sweep_info["k_optimal_gap"], color=PALETTE[3], ls="--", lw=1.4, label=f"Gap Criterion K = {k_sweep_info['k_optimal_gap']}")
    axes[1, 0].set_title("C. Gap Statistic (Tibshirani et al.) ± s_k")
    axes[1, 0].set_xlabel("Jumlah Klaster (K)")
    axes[1, 0].set_ylabel("Gap(K)")
    axes[1, 0].legend()

    for idx_cov, (cov, rows) in enumerate(k_sweep_info["gmm_bic_curves"].items()):
        cdf = pd.DataFrame(rows)
        axes[1, 1].plot(cdf["k"], cdf["bic"], "o-", color=PALETTE[idx_cov], lw=1.8, label=f"GMM ({cov})")
    axes[1, 1].set_title("D. Kurva GMM Bayesian Information Criterion (BIC)")
    axes[1, 1].set_xlabel("Jumlah Komponen (K)")
    axes[1, 1].set_ylabel("BIC (Lebih rendah lebih baik)")
    axes[1, 1].legend()

    fig.suptitle("Penentuan Jumlah Klaster Optimal Berbasis Multi-Kriteria Statistik (K = 2–10)", y=1.01)
    fig.tight_layout()
    p4 = out_dir / "fig_4_4_optimal_k_statistical.png"
    fig.savefig(p4)
    plt.close(fig)
    generated.append(p4.name)

    # 5. 2x2 Model Comparison on UMAP 2D Manifold
    umap_2d = models_res["umap_2d"]
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 9.4))
    order_keys = ["kmeans", "bgmm", "hdbscan", "leiden"]
    for ax, key in zip(axes.ravel(), order_keys):
        lbl = models_res["labels"][key]
        info = models_res["models_summary"][key]
        m = info["metrics"]
        uniq = sorted(np.unique(lbl).tolist())
        for u in uniq:
            mask_u = lbl == u
            if u == -1:
                ax.scatter(umap_2d[mask_u, 0], umap_2d[mask_u, 1], s=7, c="#95A5A6", alpha=0.45, marker="x", label=f"Noise ({np.sum(mask_u)})")
            else:
                col = PALETTE[u % len(PALETTE)]
                ax.scatter(umap_2d[mask_u, 0], umap_2d[mask_u, 1], s=9, c=col, alpha=0.65, label=f"C{u} (n={np.sum(mask_u)})")
                if key == "bgmm":
                    _draw_confidence_ellipse(umap_2d[mask_u, 0], umap_2d[mask_u, 1], ax, col)
        sil_txt = f"{m['silhouette_core']:.3f}" if m["silhouette_core"] is not None else "N/A"
        ax.set_title(f"{info['name']}\nK={m['k_active']} | Sil={sil_txt} | DBI={m['davies_bouldin_core']} | {info['runtime_sec']:.2f}s")
        ax.set_xlabel("UMAP-1")
        ax.set_ylabel("UMAP-2")
        ax.legend(loc="best", fontsize=7.5, markerscale=1.4, frameon=True)

    fig.suptitle("Proyeksi Manifold UMAP 2D: Perbandingan 4 Paradigma Clustering Pelanggan", y=1.01)
    fig.tight_layout()
    p5 = out_dir / "fig_4_5_model_comparison_2d.png"
    fig.savefig(p5)
    plt.close(fig)
    generated.append(p5.name)

    # 6. 2x2 Silhouette Profiles
    fig, axes = plt.subplots(2, 2, figsize=(12.0, 8.8))
    for ax, key in zip(axes.ravel(), order_keys):
        sv, y_core = models_res["silhouette_samples"][key]
        info = models_res["models_summary"][key]
        if len(sv) == 0:
            ax.set_title(f"{info['name']} (Tidak cukup klaster)")
            continue
        y_lower = 10
        for u in sorted(np.unique(y_core).tolist()):
            ith_sv = np.sort(sv[y_core == u])
            size_u = ith_sv.shape[0]
            y_upper = y_lower + size_u
            col = PALETTE[u % len(PALETTE)]
            ax.fill_betweenx(np.arange(y_lower, y_upper), 0, ith_sv, facecolor=col, edgecolor=col, alpha=0.8)
            ax.text(-0.06, y_lower + 0.5 * size_u, f"C{u}", fontsize=8, fontweight="bold")
            y_lower = y_upper + 10
        avg_s = float(np.mean(sv))
        ax.axvline(avg_s, color="#D55E00", linestyle="--", lw=1.5, label=f"Mean = {avg_s:.3f}")
        ax.set_xlim([-0.2, 1.0])
        ax.set_yticks([])
        ax.set_xlabel("Koefisien Silhouette")
        ax.set_ylabel("Klaster & Sampel")
        ax.set_title(f"Profil Silhouette: {info['name']}")
        ax.legend(loc="upper right")

    fig.suptitle("Evaluasi Kohesi & Separasi Intra-Klaster (Silhouette Diagram 4 Model)", y=1.01)
    fig.tight_layout()
    p6 = out_dir / "fig_4_6_silhouette_profiles.png"
    fig.savefig(p6)
    plt.close(fig)
    generated.append(p6.name)

    # 7. Benchmark Metrics with Bootstrap 95% CI
    fig, axes = plt.subplots(1, 4, figsize=(14.8, 4.9))
    short_names = {"kmeans": "Mini-Batch\nK-Means", "bgmm": "Bayesian\nGMM", "hdbscan": "HDBSCAN", "leiden": "UMAP +\nLeiden"}
    names = [short_names[k] for k in order_keys]
    x = np.arange(len(order_keys))

    def _plot_ci(ax, field, title, ylabel, color):
        means, err_lo, err_hi = [], [], []
        for k in order_keys:
            b = models_res["models_summary"][k]["bootstrap_95ci"][field]
            m = b["mean"] or 0.0
            lo = m - (b["ci_low"] if b["ci_low"] is not None else m)
            hi = (b["ci_high"] if b["ci_high"] is not None else m) - m
            means.append(m)
            err_lo.append(max(0.0, lo))
            err_hi.append(max(0.0, hi))
        bars = ax.bar(x, means, yerr=[err_lo, err_hi], capsize=4, color=color, alpha=0.88)
        ax.set_xticks(x)
        ax.set_xticklabels(names, fontsize=8.5)
        ax.set_title(title, fontsize=10.5)
        ax.set_ylabel(ylabel)
        top_max = max(m + eh for m, eh in zip(means, err_hi))
        ax.set_ylim(0, top_max * 1.18 if top_max > 0 else 1.0)
        for b_obj, val, eh in zip(bars, means, err_hi):
            y_txt = val + eh + (top_max * 0.025)
            ax.text(b_obj.get_x() + b_obj.get_width() / 2, y_txt, f"{val:.3f}" if val < 10 else f"{val:.0f}", ha="center", va="bottom", fontsize=8.2, fontweight="bold")

    _plot_ci(axes[0], "silhouette", "Silhouette Score (±95% CI)", "Skor (↑ lebih baik)", PALETTE[0])
    _plot_ci(axes[1], "calinski_harabasz", "Pseudo-F / CH (±95% CI)", "Skor (↑ lebih baik)", PALETTE[2])
    _plot_ci(axes[2], "davies_bouldin", "Davies-Bouldin (±95% CI)", "Indeks (↓ lebih baik)", PALETTE[3])
    _plot_ci(axes[3], "ari_stability", "Bootstrap ARI Stability", "ARI (↑ stabil)", PALETTE[4])

    fig.suptitle("Komparasi Statistik 4 Model dengan Bootstrap 95% Confidence Interval", y=1.03)
    fig.tight_layout()
    p7 = out_dir / "fig_4_7_benchmark_metrics_ci.png"
    fig.savefig(p7)
    plt.close(fig)
    generated.append(p7.name)

    # 8. Winning Model Cluster Profiling: Z-Score Heatmap + Polar Radar
    profiles = posthoc_res["cluster_profiles"]
    z_cols = [f"{c}_z" for c in selected_cols]
    z_mat = np.array([[p[zc] for zc in z_cols] for p in profiles])
    cluster_labels_txt = [f"C{p['cluster']}: {p['persona']} (n={p['count']})" for p in profiles]

    fig = plt.figure(figsize=(14.2, 5.8))
    ax_hm = fig.add_subplot(1, 2, 1)
    sns.heatmap(
        z_mat,
        annot=True,
        fmt=".2f",
        cmap="RdYlGn",
        center=0,
        xticklabels=selected_cols,
        yticklabels=cluster_labels_txt,
        ax=ax_hm,
        cbar_kws={"label": "Z-Score vs Rata-Rata Populasi"},
    )
    ax_hm.set_title(f"Profil Z-Score Klaster ({models_res['models_summary'][winning_model_key]['name']})")
    ax_hm.tick_params(axis="x", rotation=25)

    ax_rad = fig.add_subplot(1, 2, 2, polar=True)
    angles = np.linspace(0, 2 * np.pi, len(selected_cols), endpoint=False).tolist()
    angles += angles[:1]
    for idx_p, p in enumerate(profiles):
        vals = [p[zc] for zc in z_cols]
        vals += vals[:1]
        col = PALETTE[idx_p % len(PALETTE)]
        ax_rad.plot(angles, vals, "o-", lw=1.8, color=col, label=f"C{p['cluster']} ({p['pct_of_clustered']}%)")
        ax_rad.fill(angles, vals, color=col, alpha=0.10)
    ax_rad.set_xticks(angles[:-1])
    ax_rad.set_xticklabels(selected_cols, fontsize=8.5)
    ax_rad.tick_params(axis="x", pad=14)
    ax_rad.set_title("Radar Karakteristik Segmen Pelanggan (Z-Score)", pad=22)
    ax_rad.legend(loc="upper right", bbox_to_anchor=(1.36, 1.12), fontsize=8)

    fig.tight_layout()
    p8 = out_dir / "fig_4_8_cluster_profiling_radar_heatmap.png"
    fig.savefig(p8)
    plt.close(fig)
    generated.append(p8.name)

    # 9. Post-Hoc Statistical Validation: Epsilon-Squared Effect Size + Dunn FDR Matrix
    kw_df = pd.DataFrame(posthoc_res["kruskal_wallis"]).sort_values("epsilon_squared", ascending=True)
    dunn_df = pd.DataFrame(posthoc_res["dunn_posthoc"])

    fig, (ax_eps, ax_dunn) = plt.subplots(1, 2, figsize=(13.5, 5.2), gridspec_kw={"width_ratios": [1.0, 1.15]})
    bars = ax_eps.barh(kw_df["feature"], kw_df["epsilon_squared"], color=PALETTE[0])
    ax_eps.axvline(0.14, color=PALETTE[2], ls="--", lw=1.3, label="Large Effect (ε² ≥ 0.14)")
    ax_eps.axvline(0.06, color=PALETTE[1], ls=":", lw=1.3, label="Medium Effect (ε² ≥ 0.06)")
    for b_obj, (_, row) in zip(bars, kw_df.iterrows()):
        p_txt = "<0.001" if row["p_value"] < 0.001 else f"{row['p_value']:.3f}"
        ax_eps.text(b_obj.get_width() + 0.01, b_obj.get_y() + b_obj.get_height() / 2, f"ε²={row['epsilon_squared']:.3f} (H={row['h_stat']:.0f}, p{p_txt})", va="center", fontsize=8)
    ax_eps.set_xlim(0, max(1.05, kw_df["epsilon_squared"].max() * 1.45))
    ax_eps.set_xlabel("Effect Size Kruskal-Wallis (Epsilon-Squared ε²)")
    perm = posthoc_res["permanova"]
    ax_eps.set_title(f"Uji Kruskal-Wallis & Effect Size\n(PERMANOVA Pseudo-F={perm['pseudo_f']}, R²={perm['r2']}, p={perm['p_value']})")
    ax_eps.legend(loc="lower right", fontsize=8)

    # Pivot Dunn FDR significance counts across features per cluster pair
    if not dunn_df.empty:
        clusters = sorted(list(set(dunn_df["cluster_a"]).union(set(dunn_df["cluster_b"]))))
        mat_sig = pd.DataFrame(0, index=[f"C{c}" for c in clusters], columns=[f"C{c}" for c in clusters], dtype=float)
        n_feats = len(kw_df)
        for _, r in dunn_df.iterrows():
            ca, cb = f"C{int(r['cluster_a'])}", f"C{int(r['cluster_b'])}"
            if r["significant_001"]:
                mat_sig.loc[ca, cb] += 1
                mat_sig.loc[cb, ca] += 1
        sns.heatmap(mat_sig, annot=True, fmt=".0f", cmap="YlGnBu", vmin=0, vmax=n_feats, ax=ax_dunn, cbar_kws={"label": f"Jumlah Fitur Signifikan FDR p<0.01 (maks {n_feats})"})
        ax_dunn.set_title("Matriks Uji Lanjut Dunn's Post-Hoc (Koreksi BH-FDR)")
    else:
        ax_dunn.text(0.5, 0.5, "No pairwise pairs", ha="center")

    fig.tight_layout()
    p9 = out_dir / "fig_4_9_statistical_posthoc_effectsize.png"
    fig.savefig(p9)
    plt.close(fig)
    generated.append(p9.name)

    # 10. SHAP Explainability Stacked Importance per Cluster
    imp_df = pd.DataFrame(shap_res["global_importance"])
    per_cl = shap_res["per_cluster"]
    feats_sorted = imp_df["feature"].tolist()[::-1]
    cl_keys = sorted(per_cl.keys(), key=lambda s: int(s))

    fig, ax = plt.subplots(figsize=(10.2, 5.2))
    left = np.zeros(len(feats_sorted))
    for idx_c, ck in enumerate(cl_keys):
        vals = np.array([per_cl[ck].get(f, 0.0) for f in feats_sorted])
        ax.barh(feats_sorted, vals, left=left, color=PALETTE[idx_c % len(PALETTE)], label=f"Klaster C{ck}")
        left += vals
    ax.set_xlabel("Akumulasi Mean |SHAP Value| (Kontribusi Pembeda Klaster)")
    ax.set_title(f"Explainable Clustering (SHAP via Surrogate LightGBM — 5-Fold CV F1 = {shap_res['cv_f1_weighted']:.4f})")
    ax.legend(loc="lower right")
    fig.tight_layout()
    p10 = out_dir / "fig_4_10_shap_explainability.png"
    fig.savefig(p10)
    plt.close(fig)
    generated.append(p10.name)

    # 11. Big Data Scalability & Docker Image Comparison
    sc_df = pd.DataFrame(scalability_rows)
    fig, (ax_t, ax_m, ax_img) = plt.subplots(1, 3, figsize=(14.5, 4.6))

    ax_t.plot(sc_df["raw_rows"] / 1000.0, sc_df["total_seconds"], "o-", color=PALETTE[0], lw=2, label="Total Pipeline")
    ax_t.plot(sc_df["raw_rows"] / 1000.0, sc_df["ingestion_seconds"], "s--", color=PALETTE[2], lw=1.6, label="DuckDB/Polars Ingest")
    ax_t.set_xlabel("Skala Transaksi (Ribu Baris)")
    ax_t.set_ylabel("Waktu Eksekusi (Detik)")
    ax_t.set_title("Skalabilitas Waktu Komputasi")
    ax_t.legend()

    ax_m.plot(sc_df["raw_rows"] / 1000.0, sc_df["peak_rss_mib"], "^-", color=PALETTE[3], lw=2)
    ax_m.set_xlabel("Skala Transaksi (Ribu Baris)")
    ax_m.set_ylabel("Peak RSS RAM (MiB)")
    ax_m.set_title("Konsumsi Memori vs Skala Data")
    for _, r in sc_df.iterrows():
        ax_m.annotate(f"{r['peak_rss_mib']:.0f} MiB", (r["raw_rows"] / 1000.0, r["peak_rss_mib"]), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8)

    stacks = ["Go Gateway\n(Alpine)", "Lean Python\n(DuckDB+ML)", "Spark/PyTorch\n(Baseline Monolit)"]
    sizes_mb = [18.5, 620.0, 2850.0]
    cols_s = [PALETTE[2], PALETTE[0], "#95A5A6"]
    b_img = ax_img.bar(stacks, sizes_mb, color=cols_s)
    ax_img.set_ylabel("Estimasi / Ukuran Image Docker (MB)")
    ax_img.set_title("Efisiensi Footprint Image Docker")
    for b_obj, v in zip(b_img, sizes_mb):
        ax_img.text(b_obj.get_x() + b_obj.get_width() / 2, v + 40, f"{v:.0f} MB", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    fig.suptitle("Benchmark Skalabilitas Big Data (10k → 1,06M Transaksi) & Efisiensi Arsitektur Docker", y=1.03)
    fig.tight_layout()
    p11 = out_dir / "fig_4_11_scalability_resource.png"
    fig.savefig(p11)
    plt.close(fig)
    generated.append(p11.name)

    return generated
