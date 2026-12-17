"""FastAPI service exposing statistical diagnostics, 4-model clustering data, SSE stream & segment scoring."""
from __future__ import annotations

import asyncio
import json
import os
import pickle
import queue
import threading
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import psutil
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

from app.ingestion import DUCKDB_PATH
from app.pipeline import FIGURES_DIR, RESULTS_DIR, run_full_pipeline

app = FastAPI(title="Lean Python Big Data & Statistical Clustering Engine", version="1.0.0")


class PredictRequest(BaseModel):
    recency_days: float = Field(..., ge=0, le=2000)
    frequency: float = Field(..., ge=1, le=5000)
    monetary: float = Field(..., ge=0.01, le=10000000)
    avg_order_value: float = Field(..., ge=0.01, le=1000000)
    tenure_days: float = Field(..., ge=1, le=2000)
    basket_entropy: float = Field(..., ge=0, le=10)
    avg_items_per_order: float = Field(..., ge=1, le=5000)
    cancellation_rate: float = Field(..., ge=0, le=1)


def _load_json(name: str) -> Any:
    path = RESULTS_DIR / name
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"Artifact {name} not generated yet. Run pipeline first.")
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


@app.get("/health")
def health() -> dict[str, Any]:
    proc = psutil.Process()
    rss_mib = round(proc.memory_info().rss / (1024 * 1024), 2)
    summary_ready = (RESULTS_DIR / "metrics_summary.json").exists()
    duckdb_ready = DUCKDB_PATH.exists()
    duckdb_tables = []
    if duckdb_ready:
        try:
            con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
            duckdb_tables = [r[0] for r in con.execute("SHOW TABLES;").fetchall()]
            con.close()
        except Exception:
            duckdb_tables = []
    return {
        "status": "ok",
        "service": "analytics-engine",
        "rss_mib": rss_mib,
        "summary_ready": summary_ready,
        "duckdb_ready": duckdb_ready,
        "duckdb_tables": duckdb_tables,
    }


@app.get("/api/summary")
def get_summary() -> Any:
    return _load_json("metrics_summary.json")


@app.get("/api/clusters")
def get_clusters(model: str = Query("leiden", pattern="^(kmeans|bgmm|hdbscan|leiden)$")) -> dict[str, Any]:
    summary = _load_json("metrics_summary.json")
    scatter = _load_json("scatter_sample.json")
    return {
        "model": model,
        "model_info": summary["models"][model],
        "profiles": summary["posthoc_by_model_profiles"].get(model, []),
        "pca_explained_var": scatter["pca_explained_var"],
        "points": scatter["points"],
    }


@app.get("/api/figures/{filename}")
def get_figure(filename: str):
    if "/" in filename or "\\" in filename or not filename.endswith(".png"):
        raise HTTPException(status_code=400, detail="Invalid figure filename")
    target = FIGURES_DIR / filename
    if not target.exists():
        raise HTTPException(status_code=404, detail="Figure not found")
    return FileResponse(target, media_type="image/png")


@app.post("/api/predict-segment")
def predict_segment(req: PredictRequest) -> dict[str, Any]:
    art_path = RESULTS_DIR / "predictor_artifacts.pkl"
    if not art_path.exists():
        raise HTTPException(status_code=404, detail="Predictor artifacts not found; run pipeline first.")
    with art_path.open("rb") as f:
        art = pickle.load(f)

    req_dict = req.model_dump()
    selected_cols: list[str] = art["selected_cols"]
    x_vec = np.array([[float(req_dict[c]) for c in selected_cols]], dtype=float)
    x_scaled = art["rs"].transform(art["pt"].transform(x_vec))

    pred_cluster = int(art["surrogate_model"].predict(x_scaled)[0])
    surrogate_probs = art["surrogate_model"].predict_proba(x_scaled)[0].tolist()
    bgmm_probs = art["bgmm_model"].predict_proba(x_scaled)[0]
    top_bgmm_prob = round(float(np.max(bgmm_probs)), 4)

    profile = art["profile_map"].get(pred_cluster, {})
    persona = profile.get("persona", f"Cluster {pred_cluster}")

    recs = {
        "VIP Champions / Core Wholesale": "Prioritaskan program loyalitas eksklusif, akun manajer B2B, dan akses early-bird stok grosir.",
        "Loyal Active Regulars": "Pertahankan retensi dengan rekomendasi produk lintas-kategori (cross-sell) dan poin reward berkala.",
        "Diverse Explorer Shoppers": "Tawarkan bundling paket tematik dan diskon ambang batas minimum keranjang untuk menaikkan AOV.",
        "High-Return / Risk-Prone Buyers": "Audit alasan pembatalan order, perbaiki validasi deskripsi SKU, dan terapkan konfirmasi pra-pengiriman.",
        "Churned / Dormant One-Timers": "Jalankan kampanye reaktivasi berbasis kupon personal berbatas waktu (win-back email).",
    }
    action = recs.get(persona, "Sesuaikan penawaran promosi berbasis sensitivitas harga dan frekuensi belanja historis.")

    return {
        "winning_model": art["winning_model_key"],
        "predicted_cluster": pred_cluster,
        "persona": persona,
        "surrogate_confidence": round(float(max(surrogate_probs)), 4),
        "bgmm_posterior_peak": top_bgmm_prob,
        "cluster_profile_reference": profile,
        "recommended_action": action,
    }


@app.get("/api/run-pipeline/stream")
async def stream_pipeline():
    q: queue.Queue[dict[str, Any] | None] = queue.Queue()

    def cb(stage: str, pct: int, msg: str) -> None:
        q.put({"stage": stage, "pct": pct, "message": msg})

    def worker() -> None:
        try:
            summary = run_full_pipeline(progress_cb=cb)
            q.put({"stage": "complete", "pct": 100, "message": f"Completed in {summary['pipeline_total_seconds']}s"})
        except Exception as exc:
            q.put({"stage": "error", "pct": -1, "message": str(exc)})
        finally:
            q.put(None)

    threading.Thread(target=worker, daemon=True).start()

    async def event_gen():
        while True:
            try:
                item = q.get_nowait()
            except queue.Empty:
                await asyncio.sleep(0.25)
                continue
            if item is None:
                break
            yield f"data: {json.dumps(item)}\n\n"

    return StreamingResponse(event_gen(), media_type="text/event-stream")
