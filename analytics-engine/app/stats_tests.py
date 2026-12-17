"""Pure multivariate & inferential statistical tests for clustering validation."""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
from scipy.spatial.distance import pdist, squareform
from sklearn.cluster import MiniBatchKMeans
from sklearn.covariance import LedoitWolf
from sklearn.neighbors import NearestNeighbors
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.outliers_influence import variance_inflation_factor


def compute_distribution_diagnostics(
    df_raw: pd.DataFrame,
    df_scaled: pd.DataFrame,
    cols: list[str],
) -> list[dict[str, Any]]:
    """Compute parametric/non-parametric summary stats and KS normality before/after transformation."""
    rows: list[dict[str, Any]] = []
    for col in cols:
        x_raw = df_raw[col].to_numpy(dtype=float)
        x_tr = df_scaled[col].to_numpy(dtype=float)

        q25, q50, q75 = np.percentile(x_raw, [25, 50, 75])
        z_raw = (x_raw - np.mean(x_raw)) / (np.std(x_raw) + 1e-12)
        z_tr = (x_tr - np.mean(x_tr)) / (np.std(x_tr) + 1e-12)

        ks_raw = stats.kstest(z_raw, "norm")
        ks_tr = stats.kstest(z_tr, "norm")

        rows.append(
            {
                "feature": col,
                "mean_raw": round(float(np.mean(x_raw)), 4),
                "sd_raw": round(float(np.std(x_raw, ddof=1)), 4),
                "median_raw": round(float(q50), 4),
                "iqr_raw": round(float(q75 - q25), 4),
                "skew_raw": round(float(stats.skew(x_raw)), 4),
                "kurt_raw": round(float(stats.kurtosis(x_raw)), 4),
                "ks_stat_raw": round(float(ks_raw.statistic), 4),
                "ks_p_raw": float(ks_raw.pvalue),
                "skew_transformed": round(float(stats.skew(x_tr)), 4),
                "kurt_transformed": round(float(stats.kurtosis(x_tr)), 4),
                "ks_stat_transformed": round(float(ks_tr.statistic), 4),
                "ks_p_transformed": float(ks_tr.pvalue),
            }
        )
    return rows


def _compute_kmo_and_bartlett(X_df: pd.DataFrame) -> dict[str, Any]:
    """Compute Kaiser-Meyer-Olkin (KMO) MSA and Bartlett's Test of Sphericity."""
    corr = X_df.corr(method="pearson").to_numpy(dtype=float)
    n, p = X_df.shape
    corr = np.nan_to_num(corr, nan=0.0)
    np.fill_diagonal(corr, 1.0)

    # Regularize slightly if near-singular
    inv_corr = np.linalg.pinv(corr)
    diag = np.sqrt(np.diag(inv_corr))
    denom_mat = np.outer(diag, diag)
    partial_corr = -inv_corr / np.where(denom_mat == 0, 1e-12, denom_mat)
    np.fill_diagonal(partial_corr, 0.0)

    corr_no_diag = corr.copy()
    np.fill_diagonal(corr_no_diag, 0.0)

    sum_r2 = float(np.sum(corr_no_diag ** 2))
    sum_p2 = float(np.sum(partial_corr ** 2))
    kmo_overall = sum_r2 / (sum_r2 + sum_p2 + 1e-12)

    kmo_per_feature = {}
    for idx, col in enumerate(X_df.columns):
        r2_i = float(np.sum(corr_no_diag[idx, :] ** 2))
        p2_i = float(np.sum(partial_corr[idx, :] ** 2))
        kmo_per_feature[col] = round(r2_i / (r2_i + p2_i + 1e-12), 4)

    sign, logdet = np.linalg.slogdet(corr)
    if sign <= 0:
        eigvals = np.maximum(np.linalg.eigvalsh(corr), 1e-10)
        logdet = float(np.sum(np.log(eigvals)))
    chi2_stat = -(n - 1.0 - (2.0 * p + 5.0) / 6.0) * logdet
    chi2_stat = max(0.0, float(chi2_stat))
    dof = int(p * (p - 1) / 2)
    bartlett_p = float(stats.chi2.sf(chi2_stat, dof))

    return {
        "kmo_overall": round(float(kmo_overall), 4),
        "kmo_per_feature": kmo_per_feature,
        "bartlett_chi2": round(chi2_stat, 2),
        "bartlett_df": dof,
        "bartlett_p": bartlett_p,
    }


def compute_vif_and_adequacy(
    X_df: pd.DataFrame,
    vif_threshold: float = 5.0,
) -> dict[str, Any]:
    """Compute Spearman correlation, VIF pre/post multicollinearity pruning, KMO, and Bartlett."""
    spearman_corr = X_df.corr(method="spearman").round(4)

    def _calc_vif(df_in: pd.DataFrame) -> dict[str, float]:
        arr = df_in.to_numpy(dtype=float)
        arr_const = np.column_stack([np.ones(arr.shape[0]), arr])
        out: dict[str, float] = {}
        for i, col in enumerate(df_in.columns):
            val = float(variance_inflation_factor(arr_const, i + 1))
            out[col] = round(val, 4)
        return out

    vif_before = _calc_vif(X_df)
    selected_cols = list(X_df.columns)
    dropped_cols: list[dict[str, Any]] = []

    # Iteratively prune highest-VIF redundant feature if > threshold (keeping at least 4 features)
    while len(selected_cols) > 4:
        cur_vif = _calc_vif(X_df[selected_cols])
        max_col = max(cur_vif, key=cur_vif.get)  # type: ignore[arg-type]
        if cur_vif[max_col] <= vif_threshold:
            break
        dropped_cols.append({"feature": max_col, "vif_at_removal": cur_vif[max_col]})
        selected_cols.remove(max_col)

    vif_after = _calc_vif(X_df[selected_cols])
    adequacy_before = _compute_kmo_and_bartlett(X_df)
    adequacy_after = _compute_kmo_and_bartlett(X_df[selected_cols])

    return {
        "all_features": list(X_df.columns),
        "selected_features": selected_cols,
        "dropped_collinear_features": dropped_cols,
        "vif_threshold": vif_threshold,
        "vif_before": vif_before,
        "vif_after": vif_after,
        "spearman_corr": spearman_corr.to_dict(),
        "adequacy_before": adequacy_before,
        "adequacy_after": adequacy_after,
    }


def compute_hopkins_statistic(
    X: np.ndarray,
    sample_size: int = 500,
    n_repeats: int = 10,
    seed: int = 42,
) -> dict[str, Any]:
    """Compute Hopkins Statistic H across repeated subsamples (H > 0.75 confirms strong clusterability)."""
    rng = np.random.default_rng(seed)
    n, d = X.shape
    m = min(sample_size, max(20, int(0.15 * n)))

    mins = np.min(X, axis=0)
    maxs = np.max(X, axis=0)

    nn = NearestNeighbors(n_neighbors=2, metric="euclidean").fit(X)
    scores: list[float] = []
    for _ in range(n_repeats):
        idx = rng.choice(n, size=m, replace=False)
        X_sample = X[idx]
        U_rand = rng.uniform(low=mins, high=maxs, size=(m, d))

        w_dists, _ = nn.kneighbors(X_sample, n_neighbors=2)
        u_dists, _ = nn.kneighbors(U_rand, n_neighbors=1)

        w = np.sum(w_dists[:, 1] ** d if d <= 4 else w_dists[:, 1])
        u = np.sum(u_dists[:, 0] ** d if d <= 4 else u_dists[:, 0])
        # Standard normalized Hopkins using L2 distances (stable in d >= 5 without overflow)
        w_l2 = float(np.sum(w_dists[:, 1]))
        u_l2 = float(np.sum(u_dists[:, 0]))
        h = u_l2 / (u_l2 + w_l2 + 1e-12)
        scores.append(h)

    return {
        "hopkins_mean": round(float(np.mean(scores)), 4),
        "hopkins_sd": round(float(np.std(scores, ddof=1)), 4),
        "hopkins_min": round(float(np.min(scores)), 4),
        "hopkins_max": round(float(np.max(scores)), 4),
        "sample_size": int(m),
        "n_repeats": int(n_repeats),
        "interpretation": "Strong non-random cluster tendency (H > 0.75)" if np.mean(scores) > 0.75 else "Moderate cluster tendency",
    }


def compute_mahalanobis_outliers(X: np.ndarray, alpha: float = 0.001) -> dict[str, Any]:
    """Compute multivariate Mahalanobis squared distances D^2 vs Chi-Square critical value."""
    n, p = X.shape
    mean_vec = np.mean(X, axis=0)
    try:
        lw = LedoitWolf().fit(X)
        inv_cov = np.linalg.pinv(lw.covariance_)
    except Exception:
        cov = np.cov(X, rowvar=False)
        inv_cov = np.linalg.pinv(cov)

    diff = X - mean_vec
    d2 = np.einsum("ij,jk,ik->i", diff, inv_cov, diff)
    d2 = np.maximum(d2, 0.0)
    chi2_crit = float(stats.chi2.ppf(1.0 - alpha, df=p))
    outlier_mask = d2 > chi2_crit

    # Sorted quantiles for Q-Q plot (subsample up to 2500 sorted points for lightweight serialization)
    d2_sorted = np.sort(d2)
    probs = (np.arange(1, n + 1) - 0.5) / n
    theo_q = stats.chi2.ppf(probs, df=p)
    step = max(1, n // 1000)

    return {
        "df": int(p),
        "alpha": alpha,
        "chi2_critical": round(chi2_crit, 4),
        "outlier_count": int(np.sum(outlier_mask)),
        "outlier_pct": round(float(np.mean(outlier_mask) * 100.0), 2),
        "d2_median": round(float(np.median(d2)), 4),
        "d2_p95": round(float(np.percentile(d2, 95)), 4),
        "d2_max": round(float(np.max(d2)), 4),
        "qq_theoretical": [round(float(v), 4) for v in theo_q[::step]],
        "qq_observed": [round(float(v), 4) for v in d2_sorted[::step]],
    }


def compute_gap_statistic(
    X: np.ndarray,
    k_range: range = range(2, 11),
    n_refs: int = 15,
    seed: int = 42,
) -> list[dict[str, Any]]:
    """Tibshirani et al. (2001) Gap Statistic with Monte Carlo bounding-box reference."""
    rng = np.random.default_rng(seed)
    n, d = X.shape
    mins = np.min(X, axis=0)
    maxs = np.max(X, axis=0)

    results: list[dict[str, Any]] = []
    for k in k_range:
        km = MiniBatchKMeans(n_clusters=k, batch_size=512, n_init=5, random_state=seed)
        km.fit(X)
        log_wk = float(np.log(max(km.inertia_, 1e-12)))

        ref_log_wks = np.zeros(n_refs, dtype=float)
        for b in range(n_refs):
            ref_X = rng.uniform(low=mins, high=maxs, size=(n, d))
            ref_km = MiniBatchKMeans(n_clusters=k, batch_size=512, n_init=3, random_state=seed + b)
            ref_km.fit(ref_X)
            ref_log_wks[b] = float(np.log(max(ref_km.inertia_, 1e-12)))

        gap = float(np.mean(ref_log_wks) - log_wk)
        sd_k = float(np.std(ref_log_wks, ddof=1))
        s_k = float(sd_k * np.sqrt(1.0 + 1.0 / n_refs))
        results.append(
            {
                "k": int(k),
                "wcss": round(float(km.inertia_), 2),
                "log_wk": round(log_wk, 4),
                "gap": round(gap, 4),
                "s_k": round(s_k, 4),
            }
        )
    return results


def _compute_permanova(
    X: np.ndarray,
    labels: np.ndarray,
    n_perm: int = 499,
    max_n: int = 1200,
    seed: int = 42,
) -> dict[str, Any]:
    """Non-parametric PERMANOVA on stratified subsample using Euclidean distance matrix."""
    rng = np.random.default_rng(seed)
    mask = labels >= 0
    X_c = X[mask]
    y_c = labels[mask]

    if len(X_c) > max_n:
        # Stratified subsample
        uniq, counts = np.unique(y_c, return_counts=True)
        idx_list = []
        for u, c in zip(uniq, counts):
            take = max(10, int(round(max_n * (c / len(y_c)))))
            u_idx = np.where(y_c == u)[0]
            take = min(take, len(u_idx))
            idx_list.append(rng.choice(u_idx, size=take, replace=False))
        sel = np.concatenate(idx_list)
        X_c = X_c[sel]
        y_c = y_c[sel]

    n = len(y_c)
    uniq_groups = np.unique(y_c)
    k = len(uniq_groups)
    if k < 2:
        return {"pseudo_f": 0.0, "r2": 0.0, "p_value": 1.0, "n_subsample": int(n), "n_permutations": 0}

    D2 = squareform(pdist(X_c, metric="euclidean")) ** 2
    ss_total = float(np.sum(D2) / (2.0 * n))

    def _ss_within(lbls: np.ndarray) -> float:
        ssw = 0.0
        for g in uniq_groups:
            g_idx = np.where(lbls == g)[0]
            ng = len(g_idx)
            if ng > 1:
                sub = D2[np.ix_(g_idx, g_idx)]
                ssw += float(np.sum(sub) / (2.0 * ng))
        return ssw

    ss_within_obs = _ss_within(y_c)
    ss_between_obs = max(0.0, ss_total - ss_within_obs)
    f_obs = (ss_between_obs / (k - 1)) / (ss_within_obs / max(1, n - k) + 1e-12)
    r2_obs = ss_between_obs / (ss_total + 1e-12)

    ge_count = 1
    for _ in range(n_perm):
        perm_y = rng.permutation(y_c)
        ssw_p = _ss_within(perm_y)
        ssb_p = max(0.0, ss_total - ssw_p)
        f_p = (ssb_p / (k - 1)) / (ssw_p / max(1, n - k) + 1e-12)
        if f_p >= f_obs:
            ge_count += 1

    p_val = ge_count / (n_perm + 1.0)
    return {
        "pseudo_f": round(float(f_obs), 2),
        "r2": round(float(r2_obs), 4),
        "p_value": round(float(p_val), 4),
        "n_subsample": int(n),
        "n_permutations": int(n_perm),
    }


def _dunn_posthoc(values: np.ndarray, labels: np.ndarray) -> list[dict[str, Any]]:
    """Pairwise Dunn's non-parametric rank-sum test with tie correction and BH-FDR."""
    n = len(values)
    ranks = stats.rankdata(values)
    _, tie_counts = np.unique(values, return_counts=True)
    tie_sum = float(np.sum(tie_counts ** 3 - tie_counts))
    tie_corr = tie_sum / (12.0 * (n - 1.0)) if n > 1 else 0.0
    var_base = (n * (n + 1.0)) / 12.0 - tie_corr

    groups = sorted(np.unique(labels).tolist())
    mean_ranks = {g: float(np.mean(ranks[labels == g])) for g in groups}
    ns = {g: int(np.sum(labels == g)) for g in groups}

    pairs: list[tuple[int, int]] = []
    p_raw: list[float] = []
    z_vals: list[float] = []
    for i in range(len(groups)):
        for j in range(i + 1, len(groups)):
            g1, g2 = groups[i], groups[j]
            se = np.sqrt(max(1e-12, var_base * (1.0 / ns[g1] + 1.0 / ns[g2])))
            z = (mean_ranks[g1] - mean_ranks[g2]) / se
            p = float(2.0 * stats.norm.sf(abs(z)))
            pairs.append((int(g1), int(g2)))
            z_vals.append(float(z))
            p_raw.append(p)

    if not p_raw:
        return []
    _, p_fdr, _, _ = multipletests(p_raw, method="fdr_bh")
    out: list[dict[str, Any]] = []
    for (g1, g2), z, pr, pf in zip(pairs, z_vals, p_raw, p_fdr):
        out.append(
            {
                "cluster_a": g1,
                "cluster_b": g2,
                "z_stat": round(z, 3),
                "p_raw": float(pr),
                "p_fdr": float(pf),
                "significant_005": bool(pf < 0.05),
                "significant_001": bool(pf < 0.01),
            }
        )
    return out


def compute_posthoc_validation(
    df_raw: pd.DataFrame,
    X_scaled: np.ndarray,
    labels: np.ndarray,
    feature_cols: list[str],
) -> dict[str, Any]:
    """Run PERMANOVA, Kruskal-Wallis H, Epsilon-Squared effect size, Dunn's FDR, and profiling."""
    mask = labels >= 0
    df_c = df_raw.loc[mask].copy()
    y_c = labels[mask]
    n_c = len(y_c)
    groups = sorted(np.unique(y_c).tolist())
    k_c = len(groups)

    permanova = _compute_permanova(X_scaled, labels)

    kruskal_rows: list[dict[str, Any]] = []
    dunn_rows: list[dict[str, Any]] = []
    for col in feature_cols:
        vals = df_c[col].to_numpy(dtype=float)
        group_arrays = [vals[y_c == g] for g in groups]
        h_stat, p_val = stats.kruskal(*group_arrays)
        eps2 = max(0.0, float((h_stat - k_c + 1.0) / max(1, n_c - k_c)))
        kruskal_rows.append(
            {
                "feature": col,
                "h_stat": round(float(h_stat), 2),
                "p_value": float(p_val),
                "epsilon_squared": round(eps2, 4),
                "effect_magnitude": "Large" if eps2 >= 0.14 else ("Medium" if eps2 >= 0.06 else "Small"),
            }
        )
        for drow in _dunn_posthoc(vals, y_c):
            drow["feature"] = col
            dunn_rows.append(drow)

    # Profiling summary per cluster (Mean, SD, Median, IQR, and Z-score vs overall)
    overall_means = df_c[feature_cols].mean()
    overall_stds = df_c[feature_cols].std(ddof=1).replace(0, 1.0)

    profile_rows: list[dict[str, Any]] = []
    for g in groups:
        sub = df_c[y_c == g]
        row: dict[str, Any] = {
            "cluster": int(g),
            "count": int(len(sub)),
            "pct_of_clustered": round(float(len(sub) / n_c * 100.0), 2),
            "pct_of_total": round(float(len(sub) / len(labels) * 100.0), 2),
        }
        for col in feature_cols:
            arr = sub[col].to_numpy(dtype=float)
            q25, q50, q75 = np.percentile(arr, [25, 50, 75])
            row[f"{col}_mean"] = round(float(np.mean(arr)), 3)
            row[f"{col}_sd"] = round(float(np.std(arr, ddof=1)), 3)
            row[f"{col}_median"] = round(float(q50), 3)
            row[f"{col}_iqr"] = round(float(q75 - q25), 3)
            row[f"{col}_z"] = round(float((np.mean(arr) - overall_means[col]) / overall_stds[col]), 3)
        profile_rows.append(row)

    # Assign descriptive business personas based on RFM Z-scores
    _assign_personas(profile_rows)

    return {
        "n_clustered": int(n_c),
        "n_noise": int(np.sum(labels < 0)),
        "k_clusters": int(k_c),
        "permanova": permanova,
        "kruskal_wallis": kruskal_rows,
        "dunn_posthoc": dunn_rows,
        "cluster_profiles": profile_rows,
    }


def _assign_personas(profiles: list[dict[str, Any]]) -> None:
    """Heuristically assign clear, non-overlapping segment names from behavioral Z-scores."""
    # Sort clusters by monetary_mean descending (or avg_order_value * frequency proxy)
    def value_score(p: dict[str, Any]) -> float:
        return p.get("monetary_z", p.get("avg_order_value_z", 0.0)) + p.get("frequency_z", 0.0) - 0.8 * p.get("recency_days_z", 0.0)

    ranked = sorted(profiles, key=value_score, reverse=True)
    used_names: set[str] = set()
    for rank_idx, p in enumerate(ranked):
        r_z = p.get("recency_days_z", 0.0)
        f_z = p.get("frequency_z", 0.0)
        m_z = p.get("monetary_z", p.get("avg_order_value_z", 0.0))
        c_z = p.get("cancellation_rate_z", 0.0)
        e_z = p.get("basket_entropy_z", 0.0)

        if rank_idx == 0 and f_z > 0.3:
            name = "VIP Champions / Core Wholesale"
        elif c_z > 0.8:
            name = "High-Return / Risk-Prone Buyers"
        elif r_z > 0.5 and f_z < -0.1:
            name = "Churned / Dormant One-Timers"
        elif r_z < -0.2 and f_z >= 0.0:
            name = "Loyal Active Regulars"
        elif e_z > 0.2 and m_z <= 0.2:
            name = "Diverse Explorer Shoppers"
        else:
            name = f"Developing Mid-Tier Segment #{p['cluster']}"

        if name in used_names:
            name = f"{name} ({p['cluster']})"
        used_names.add(name)
        p["persona"] = name
