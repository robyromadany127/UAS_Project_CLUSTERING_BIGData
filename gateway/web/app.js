const PALETTE = ["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#56B4E9", "#F0E442", "#332288"];
let summaryData = null;
let scatterCache = {};

document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById(btn.dataset.tab).classList.add("active");
  });
});

function kpiCard(label, val, sub) {
  return `<div class="kpi"><div class="label">${label}</div><div class="val">${val}</div><div class="sub">${sub}</div></div>`;
}

async function loadHealth() {
  try {
    const res = await fetch("/health");
    const h = await res.json();
    const eng = h.analytics_engine || {};
    document.getElementById("health-pill").textContent =
      `Go RAM: ${h.go_alloc_mib} MiB | Python RSS: ${eng.rss_mib || "?"} MiB | Cache Hit: ${h.cache_hit_pct}%`;
    document.getElementById("kpi-tab4").innerHTML = [
      kpiCard("Go Gateway Alloc", `${h.go_alloc_mib} MiB`, `Goroutines: ${h.goroutines}`),
      kpiCard("Python Engine RSS", `${eng.rss_mib || "?"} MiB`, `Zero PyTorch / Spark`),
      kpiCard("Go TTL Cache Hits", `${h.cache_hits} / ${h.cache_hits + h.cache_misses}`, `Hit Ratio: ${h.cache_hit_pct}%`),
      kpiCard("DuckDB Tables", `${(eng.duckdb_tables || []).length}`, (eng.duckdb_tables || []).join(", ") || "N/A"),
    ].join("");
  } catch (err) {
    document.getElementById("health-pill").textContent = "Gateway Offline";
  }
}

async function loadSummary() {
  const res = await fetch("/api/summary");
  if (!res.ok) return;
  summaryData = await res.json();
  const ing = summaryData.ingestion;
  const hop = summaryData.hopkins;
  const ad = summaryData.vif_and_adequacy.adequacy_after;
  const mah = summaryData.mahalanobis;

  document.getElementById("kpi-tab1").innerHTML = [
    kpiCard("Transaksi Mentah", ing.raw_rows.toLocaleString("id-ID"), `${ing.raw_xlsx_mb} MB XLSX -> ${ing.clean_parquet_mb} MB Parquet`),
    kpiCard("Pelanggan Unik", ing.unique_customers.toLocaleString("id-ID"), `${ing.unique_countries} Negara`),
    kpiCard("Hopkins Statistic (H)", hop.hopkins_mean.toFixed(4), `± ${hop.hopkins_sd.toFixed(4)} (>0.75 = Kuat)`),
    kpiCard("KMO & Bartlett", ad.kmo_overall.toFixed(4), `χ²=${ad.bartlett_chi2} (p < 0.001)`),
    kpiCard("Outlier Mahalanobis", `${mah.outlier_count} (${mah.outlier_pct}%)`, `χ² crit = ${mah.chi2_critical}`),
    kpiCard("Model Terbaik", summaryData.models[summaryData.winning_model_key].name, `Total Pipeline: ${summaryData.pipeline_total_seconds}s`),
  ].join("");

  // VIF Table
  const vb = summaryData.vif_and_adequacy.vif_before;
  const va = summaryData.vif_and_adequacy.vif_after;
  const vifRows = Object.keys(vb).map((f) => {
    const afterVal = va[f] !== undefined ? va[f].toFixed(3) : "<em>Dihapus (Koliner)</em>";
    const status = va[f] !== undefined ? "Lolos (&lt;5)" : "Pruned";
    return `<tr><td>${f}</td><td>${vb[f].toFixed(3)}</td><td>${afterVal}</td><td>${status}</td></tr>`;
  }).join("");
  document.getElementById("vif-table-wrap").innerHTML =
    `<table><thead><tr><th>Fitur</th><th>VIF Awal</th><th>VIF Akhir</th><th>Status</th></tr></thead><tbody>${vifRows}</tbody></table>`;

  // Distribution diagnostics
  const distRows = summaryData.distribution_diagnostics.map((d) =>
    `<tr><td>${d.feature}</td><td>${d.median_raw.toFixed(2)} (IQR ${d.iqr_raw.toFixed(2)})</td><td>${d.skew_raw.toFixed(2)}</td><td>${d.skew_transformed.toFixed(2)}</td></tr>`
  ).join("");
  document.getElementById("dist-table-wrap").innerHTML =
    `<table><thead><tr><th>Fitur</th><th>Median Raw (IQR)</th><th>Skew Awal</th><th>Skew Yeo-Johnson</th></tr></thead><tbody>${distRows}</tbody></table>`;

  // 4-Model comparison table
  const mKeys = ["kmeans", "bgmm", "hdbscan", "leiden"];
  const mRows = mKeys.map((k) => {
    const m = summaryData.models[k];
    const mm = m.metrics;
    const b = m.bootstrap_95ci;
    const silCI = b.silhouette.mean !== null ? `${b.silhouette.mean.toFixed(3)} [${b.silhouette.ci_low.toFixed(3)}, ${b.silhouette.ci_high.toFixed(3)}]` : "N/A";
    const ariCI = b.ari_stability.mean !== null ? `${b.ari_stability.mean.toFixed(3)} [${b.ari_stability.ci_low.toFixed(3)}, ${b.ari_stability.ci_high.toFixed(3)}]` : "N/A";
    return `<tr>
      <td><strong>${m.name}</strong>${k === summaryData.winning_model_key ? " ⭐" : ""}</td>
      <td>${mm.k_active} (${mm.noise_pct}% noise)</td>
      <td>${mm.silhouette_core ?? "N/A"}</td>
      <td>${mm.calinski_harabasz_core ?? "N/A"}</td>
      <td>${mm.davies_bouldin_core ?? "N/A"}</td>
      <td>${silCI}</td>
      <td>${ariCI}</td>
      <td>${m.runtime_sec}s</td>
    </tr>`;
  }).join("");
  document.getElementById("model-comp-table").innerHTML =
    `<table><thead><tr><th>Model</th><th>Klaster (Noise)</th><th>Silhouette</th><th>Pseudo-F (CH)</th><th>DBI</th><th>Bootstrap Sil (95% CI)</th><th>ARI Stability (95% CI)</th><th>Runtime</th></tr></thead><tbody>${mRows}</tbody></table>`;

  // Tab 3: PERMANOVA & Kruskal-Wallis
  const ph = summaryData.posthoc_winning;
  const pm = ph.permanova;
  document.getElementById("permanova-banner").innerHTML =
    `<strong>PERMANOVA Multivariat (${pm.n_permutations} permutasi, n=${pm.n_subsample}):</strong> Pseudo-F = <strong>${pm.pseudo_f}</strong>, R² = <strong>${pm.r2}</strong>, p-value = <strong>${pm.p_value}</strong>`;

  const kwRows = ph.kruskal_wallis.map((r) =>
    `<tr><td>${r.feature}</td><td>${r.h_stat}</td><td>${r.p_value < 0.001 ? "&lt; 0.001" : r.p_value.toFixed(4)}</td><td><strong>${r.epsilon_squared.toFixed(4)}</strong> (${r.effect_magnitude})</td></tr>`
  ).join("");
  document.getElementById("kruskal-table-wrap").innerHTML =
    `<table><thead><tr><th>Fitur</th><th>Kruskal H</th><th>p-value</th><th>Effect Size (ε²)</th></tr></thead><tbody>${kwRows}</tbody></table>`;

  // Profiles table
  const profRows = ph.cluster_profiles.map((p) =>
    `<tr><td><strong>C${p.cluster}</strong></td><td>${p.persona}</td><td>${p.count} (${p.pct_of_clustered}%)</td><td>${p.recency_days_median} d</td><td>${p.frequency_median}x</td><td>£${p.monetary_median}</td><td>£${p.avg_order_value_median}</td><td>${(p.cancellation_rate_mean * 100).toFixed(1)}%</td></tr>`
  ).join("");
  document.getElementById("profiles-table-wrap").innerHTML =
    `<table><thead><tr><th>ID</th><th>Persona Segmen</th><th>Populasi</th><th>Median Recency</th><th>Median Freq</th><th>Median Monetary</th><th>Median AOV</th><th>Mean Cancel</th></tr></thead><tbody>${profRows}</tbody></table>`;

  // Tab 4: Scalability
  const scRows = (summaryData.scalability_benchmark || []).map((r) =>
    `<tr><td>${r.raw_rows.toLocaleString("id-ID")}</td><td>${r.customers.toLocaleString("id-ID")}</td><td>${r.ingestion_seconds}s</td><td>${r.total_seconds}s</td><td>${r.peak_rss_mib} MiB</td></tr>`
  ).join("");
  document.getElementById("scalability-table-wrap").innerHTML =
    `<table><thead><tr><th>Baris Mentah</th><th>Pelanggan Unik</th><th>Ingesti DuckDB</th><th>Total Pipeline</th><th>Peak RSS</th></tr></thead><tbody>${scRows}</tbody></table>`;
}

async function renderScatter() {
  const model = document.getElementById("model-select").value;
  const proj = document.getElementById("proj-select").value;
  if (!scatterCache[model]) {
    const res = await fetch(`/api/clusters?model=${model}`);
    if (!res.ok) return;
    scatterCache[model] = await res.json();
  }
  const data = scatterCache[model];
  const pts = data.points;
  const canvas = document.getElementById("scatter-canvas");
  const ctx = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height, pad = 36;
  ctx.clearRect(0, 0, W, H);

  const xs = pts.map((p) => (proj === "umap" ? p.ux : p.px));
  const ys = pts.map((p) => (proj === "umap" ? p.uy : p.py));
  const minX = Math.min(...xs), maxX = Math.max(...xs);
  const minY = Math.min(...ys), maxY = Math.max(...ys);

  const toX = (x) => pad + ((x - minX) / (maxX - minX + 1e-9)) * (W - 2 * pad);
  const toY = (y) => H - pad - ((y - minY) / (maxY - minY + 1e-9)) * (H - 2 * pad);

  const counts = {};
  const drawn = [];
  pts.forEach((p) => {
    const lbl = p[model];
    counts[lbl] = (counts[lbl] || 0) + 1;
    const cx = toX(proj === "umap" ? p.ux : p.px);
    const cy = toY(proj === "umap" ? p.uy : p.py);
    ctx.fillStyle = lbl < 0 ? "rgba(149,165,166,0.5)" : PALETTE[lbl % PALETTE.length] + "AA";
    ctx.beginPath();
    ctx.arc(cx, cy, lbl < 0 ? 2.2 : 2.8, 0, Math.PI * 2);
    ctx.fill();
    drawn.push({ cx, cy, p, lbl });
  });

  // Legend
  const keys = Object.keys(counts).map(Number).sort((a, b) => a - b);
  document.getElementById("cluster-legend").innerHTML = keys.map((k) => {
    const col = k < 0 ? "#95a5a6" : PALETTE[k % PALETTE.length];
    const name = k < 0 ? "Noise / Outlier" : `Klaster C${k}`;
    return `<span class="legend-item"><span class="dot" style="background:${col}"></span>${name} (${counts[k]})</span>`;
  }).join("");

  const tip = document.getElementById("scatter-tooltip");
  canvas.onmousemove = (ev) => {
    const rect = canvas.getBoundingClientRect();
    const mx = (ev.clientX - rect.left) * (W / rect.width);
    const my = (ev.clientY - rect.top) * (H / rect.height);
    let nearest = null, bestD = 64;
    for (let i = 0; i < drawn.length; i++) {
      const dx = drawn[i].cx - mx, dy = drawn[i].cy - my;
      const d = dx * dx + dy * dy;
      if (d < bestD) { bestD = d; nearest = drawn[i]; }
    }
    if (!nearest) { tip.classList.add("hidden"); return; }
    const pt = nearest.p;
    tip.innerHTML = `<strong>Customer ${pt.id}</strong> (C${nearest.lbl})<br>Recency: ${pt.recency_days}d | Freq: ${pt.frequency}x<br>Monetary: £${pt.monetary} | AOV: £${pt.avg_order_value}`;
    tip.style.left = `${ev.offsetX + 12}px`;
    tip.style.top = `${ev.offsetY + 12}px`;
    tip.classList.remove("hidden");
  };
  canvas.onmouseleave = () => tip.classList.add("hidden");
}

document.getElementById("model-select").addEventListener("change", renderScatter);
document.getElementById("proj-select").addEventListener("change", renderScatter);

document.getElementById("predict-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const payload = Object.fromEntries([...fd.entries()].map(([k, v]) => [k, parseFloat(v)]));
  const res = await fetch("/api/predict-segment", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  document.getElementById("predict-result").innerHTML = `
    <div class="banner">
      <strong>Prediksi Klaster: C${data.predicted_cluster} — ${data.persona}</strong><br>
      Model: ${data.winning_model} | Keyakinan Surrogate: ${(data.surrogate_confidence * 100).toFixed(1)}% | BGMM Peak Posterior: ${(data.bgmm_posterior_peak * 100).toFixed(1)}%<br>
      <em>Rekomendasi Aksi:</em> ${data.recommended_action}
    </div>`;
});

document.getElementById("btn-cache-test").addEventListener("click", async () => {
  const log = document.getElementById("telemetry-log");
  const t0 = performance.now();
  const r1 = await fetch("/api/summary");
  const dt1 = (performance.now() - t0).toFixed(2);
  const t1 = performance.now();
  const r2 = await fetch("/api/summary");
  const dt2 = (performance.now() - t1).toFixed(2);
  log.textContent =
    `Probe #1: HTTP ${r1.status} | X-Cache=${r1.headers.get("X-Cache")} | Gateway Latency=${r1.headers.get("X-Cache-Latency-Ms")} ms (Browser RTT ${dt1} ms)\n` +
    `Probe #2: HTTP ${r2.status} | X-Cache=${r2.headers.get("X-Cache")} | Gateway Latency=${r2.headers.get("X-Cache-Latency-Ms")} ms (Browser RTT ${dt2} ms)`;
  loadHealth();
});

document.getElementById("btn-sse-run").addEventListener("click", () => {
  const log = document.getElementById("telemetry-log");
  log.textContent = "Menghubungkan ke SSE stream /api/run-pipeline/stream...\n";
  const es = new EventSource("/api/run-pipeline/stream");
  es.onmessage = (ev) => {
    const d = JSON.parse(ev.data);
    log.textContent += `[${d.pct}%] ${d.stage}: ${d.message}\n`;
    log.scrollTop = log.scrollHeight;
    if (d.stage === "complete" || d.stage === "error") {
      es.close();
      loadSummary();
      loadHealth();
    }
  };
  es.onerror = () => { log.textContent += "SSE stream ditutup.\n"; es.close(); };
});

(async function init() {
  await loadHealth();
  await loadSummary();
  await renderScatter();
})();
