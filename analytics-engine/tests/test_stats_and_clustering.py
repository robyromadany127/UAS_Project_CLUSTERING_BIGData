"""Unit tests for statistical diagnostics, 4 clustering paradigms, and FastAPI endpoints."""
from __future__ import annotations

import numpy as np
import pandas as pd
from fastapi.testclient import TestClient
from sklearn.datasets import make_blobs

from app.clustering import run_all_models, run_optimal_k_sweep
from app.main import app
from app.stats_tests import (
    compute_hopkins_statistic,
    compute_mahalanobis_outliers,
    compute_posthoc_validation,
    compute_vif_and_adequacy,
)


def test_hopkins_distinguishes_clustered_vs_uniform():
    rng = np.random.default_rng(42)
    X_blobs, _ = make_blobs(n_samples=600, n_features=5, centers=4, cluster_std=0.45, random_state=42)
    X_unif = rng.uniform(-5, 5, size=(600, 5))

    h_blobs = compute_hopkins_statistic(X_blobs, sample_size=150, n_repeats=5, seed=42)
    h_unif = compute_hopkins_statistic(X_unif, sample_size=150, n_repeats=5, seed=42)

    assert h_blobs["hopkins_mean"] > 0.75
    assert h_blobs["hopkins_mean"] > h_unif["hopkins_mean"] + 0.15


def test_vif_prunes_collinear_feature():
    rng = np.random.default_rng(7)
    n = 300
    f1 = rng.normal(0, 1, n)
    f2 = rng.normal(0, 1, n)
    f3 = 0.55 * f1 + rng.normal(0, 0.8, n)
    f4 = rng.normal(0, 1, n)
    f_col = 2.0 * f1 + 1.5 * f2 + rng.normal(0, 0.05, n)

    df = pd.DataFrame({"f1": f1, "f2": f2, "f3": f3, "f4": f4, "f_col": f_col})
    res = compute_vif_and_adequacy(df, vif_threshold=5.0)

    assert len(res["dropped_collinear_features"]) >= 1
    assert all(v <= 5.0 for v in res["vif_after"].values())
    assert res["adequacy_before"]["bartlett_p"] < 0.001
    assert res["adequacy_after"]["bartlett_p"] < 0.05


def test_mahalanobis_detects_injected_outliers():
    rng = np.random.default_rng(11)
    X = rng.normal(0, 1, size=(200, 5))
    X[:5] = 8.0
    res = compute_mahalanobis_outliers(X, alpha=0.001)
    assert res["outlier_count"] >= 5


def test_four_models_and_posthoc_on_synthetic_blobs():
    X, _ = make_blobs(n_samples=450, n_features=5, centers=4, cluster_std=0.55, random_state=42)
    cols = [f"feat_{i}" for i in range(5)]
    df_raw = pd.DataFrame(X + 10.0, columns=cols)

    k_info = run_optimal_k_sweep(X, k_range=range(2, 6), seed=42)
    assert 2 <= k_info["k_selected"] <= 5

    models_res = run_all_models(X, k_star=4, seed=42)
    for key in ["kmeans", "bgmm", "hdbscan", "leiden"]:
        m = models_res["models_summary"][key]["metrics"]
        assert m["k_active"] >= 2
        assert m["silhouette_core"] is not None

    posthoc = compute_posthoc_validation(df_raw, X, models_res["labels"]["leiden"], cols)
    assert posthoc["permanova"]["p_value"] <= 0.05
    assert all(r["p_value"] < 0.01 for r in posthoc["kruskal_wallis"])
    assert len(posthoc["dunn_posthoc"]) >= 1


def test_fastapi_health_endpoint():
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["service"] == "analytics-engine"
