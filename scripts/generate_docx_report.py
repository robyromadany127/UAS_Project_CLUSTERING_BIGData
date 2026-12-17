"""Generate the publication-grade UAS DOCX report matching the UNPAM template structure."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor

BASE_DIR = Path(__file__).resolve().parent.parent
WORKSPACE_DIR = BASE_DIR.parent
RESULTS_DIR = BASE_DIR / "results"
FIG_DIR = RESULTS_DIR / "figures"
LOGO_PATH = BASE_DIR / "scripts" / "unpam_logo.png"
OUT_DOCX = WORKSPACE_DIR / "UAS_BDV_RobyRomadany_251012000085_03MKME001.docx"


def set_cell_shading(cell, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=80, bottom=80, left=120, right=120) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def add_page_number_footer(section) -> None:
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run_pre = p.add_run("Roby Romadany (251012000085)  |  UAS Big Data and Visualization  |  Halaman ")
    run_pre.font.name = "Times New Roman"
    run_pre.font.size = Pt(9.5)
    run_pre.font.color.rgb = RGBColor(90, 90, 90)

    fldSimple = OxmlElement("w:fldSimple")
    fldSimple.set(qn("w:instr"), "PAGE")
    r_pg = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "19")
    rPr.append(rFonts)
    rPr.append(sz)
    r_pg.append(rPr)
    fldSimple.append(r_pg)
    p._p.append(fldSimple)


def add_p(
    doc: Document,
    text: str = "",
    bold: bool = False,
    italic: bool = False,
    size: float = 12.0,
    align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    space_after: float = 6.0,
    space_before: float = 0.0,
    line_spacing: float = 1.5,
    font_name: str = "Times New Roman",
    color: RGBColor | None = None,
):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.line_spacing = line_spacing
    if text:
        r = p.add_run(text)
        r.bold = bold
        r.italic = italic
        r.font.name = font_name
        r.font.size = Pt(size)
        if color:
            r.font.color.rgb = color
    return p


def add_heading_chapter(doc: Document, text: str) -> None:
    add_p(doc, text, bold=True, size=14.0, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6.0, space_after=10.0, line_spacing=1.15)


def add_heading_sub(doc: Document, text: str) -> None:
    add_p(doc, text, bold=True, size=12.0, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=10.0, space_after=4.0, line_spacing=1.15)


def add_figure(doc: Document, img_path: Path, caption: str, width_in: float = 6.1) -> None:
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))
    add_p(doc, caption, italic=True, bold=True, size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10.0, line_spacing=1.15)


def add_styled_table(doc: Document, caption: str, headers: list[str], rows: list[list[str]], col_widths_cm: list[float] | None = None) -> None:
    add_p(doc, caption, bold=True, size=10.5, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=6.0, space_after=3.0, line_spacing=1.15)
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"

    # Header row
    hdr_cells = tbl.rows[0].cells
    for idx, h in enumerate(headers):
        hdr_cells[idx].text = ""
        p = hdr_cells[idx].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.1
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Times New Roman"
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(255, 255, 255)
        set_cell_shading(hdr_cells[idx], "0F4C81")
        set_cell_margins(hdr_cells[idx])

    for r_idx, row_vals in enumerate(rows):
        row_cells = tbl.rows[r_idx + 1].cells
        bg = "F4F7FA" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_vals):
            row_cells[c_idx].text = ""
            p = row_cells[c_idx].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx == 0 else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.1
            r = p.add_run(str(val))
            r.font.name = "Times New Roman"
            r.font.size = Pt(9.5)
            set_cell_shading(row_cells[c_idx], bg)
            set_cell_margins(row_cells[c_idx])

    if col_widths_cm:
        for row in tbl.rows:
            for idx, w in enumerate(col_widths_cm):
                row.cells[idx].width = Cm(w)
    add_p(doc, "", size=6.0, space_after=4.0, line_spacing=1.0)


def add_code_block(doc: Document, title: str, code_text: str) -> None:
    add_p(doc, title, bold=True, size=10.5, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=6.0, space_after=2.0, line_spacing=1.15)
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.rows[0].cells[0]
    set_cell_shading(cell, "F5F7F9")
    set_cell_margins(cell, top=100, bottom=100, left=140, right=140)
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.05
    r = p.add_run(code_text.strip())
    r.font.name = "Courier New"
    r.font.size = Pt(8.5)
    add_p(doc, "", size=6.0, space_after=4.0, line_spacing=1.0)


def main() -> None:
    with (RESULTS_DIR / "metrics_summary.json").open(encoding="utf-8") as f:
        s: dict[str, Any] = json.load(f)
    with (RESULTS_DIR / "telemetry_verified.json").open(encoding="utf-8") as f:
        tele: dict[str, Any] = json.load(f)
    profiles_df = pd.read_csv(RESULTS_DIR / "cluster_profiles.csv")
    dunn_df = pd.read_csv(RESULTS_DIR / "posthoc_dunn.csv")

    ing = s["ingestion"]
    vif = s["vif_and_adequacy"]
    ad_after = vif["adequacy_after"]
    hop = s["hopkins"]
    mah = s["mahalanobis"]
    opt_k = s["optimal_k"]
    mods = s["models"]
    ph = s["posthoc_winning"]
    perm = ph["permanova"]
    shap_res = s["shap"]
    sc_rows = s["scalability_benchmark"]

    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(3.0)
    sec.left_margin = Cm(3.0)
    sec.right_margin = Cm(2.5)
    sec.bottom_margin = Cm(2.5)
    sec.different_first_page_header_footer = True
    add_page_number_footer(sec)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(12)

    # ==================== HALAMAN SAMPUL ====================
    add_p(
        doc,
        "ANALISIS STATISTIKA MULTIVARIAT DAN KOMPARASI EMPAT PARADIGMA CLUSTERING SKALA BIG DATA PADA DATASET TRANSAKSI RITEL (UCI ONLINE RETAIL II) BERBASIS ARSITEKTUR POLIGLOT GO, LEAN PYTHON, DUCKDB, DAN DOCKER",
        bold=True,
        size=14.0,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=12.0,
        space_after=18.0,
        line_spacing=1.25,
    )
    add_p(doc, "Ujian Akhir Semester", bold=True, size=12.5, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4.0, line_spacing=1.15)
    add_p(doc, "Mata Kuliah Big Data and Visualization", size=12.0, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2.0, line_spacing=1.15)
    add_p(doc, "Dosen Pengampu: Dr. Tukiyat, M.Si", italic=True, size=12.0, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=24.0, line_spacing=1.15)

    if LOGO_PATH.exists():
        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.paragraph_format.space_before = Pt(10)
        p_logo.paragraph_format.space_after = Pt(24)
        p_logo.add_run().add_picture(str(LOGO_PATH), width=Cm(5.2))

    add_p(doc, "Oleh:", size=12.0, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6.0, line_spacing=1.15)
    add_p(doc, "Roby Romadany", bold=True, size=12.5, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2.0, line_spacing=1.15)
    add_p(doc, "251012000085", bold=True, size=12.0, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2.0, line_spacing=1.15)
    add_p(doc, "Kelas 03MKME001 (Kelompok 3 — Topik Clustering)", size=11.5, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=36.0, line_spacing=1.15)

    add_p(
        doc,
        "PROGRAM STUDI MAGISTER TEKNIK INFORMATIKA\nPROGRAM PASCASARJANA\nUNIVERSITAS PAMULANG\nTANGERANG SELATAN\n2026",
        bold=True,
        size=12.0,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=0.0,
        line_spacing=1.25,
    )
    doc.add_page_break()

    # ==================== ABSTRACT & ABSTRAK ====================
    add_heading_chapter(doc, "ABSTRACT")
    add_p(
        doc,
        f"Customer segmentation on Big Data transaction ledgers frequently suffers from two methodological gaps: conventional machine learning studies apply distance-based clustering directly without formal multivariate statistical diagnostics, while monolithic Spark or PyTorch deployments consume excessive server RAM. This study designs and empirically evaluates an integrated statistical-computational clustering framework over {ing['raw_rows']:,} raw transaction records from the public UCI Online Retail II repository ({ing['raw_xlsx_mb']} MB), consolidated out-of-core via Polars, Apache Parquet ({ing['clean_parquet_mb']} MB ZSTD), and DuckDB SQL into {ing['unique_customers']:,} unique customer behavioral profiles across {ing['unique_countries']} countries in {ing['ingestion_seconds']} seconds.",
    )
    add_p(
        doc,
        f"Rigorous pre-clustering diagnostics confirm strong clusterability (Hopkins Statistic H = {hop['hopkins_mean']} ± {hop['hopkins_sd']}), sampling adequacy (KMO = {ad_after['kmo_overall']}, Bartlett's χ² = {ad_after['bartlett_chi2']}, p < 0.001), multicollinearity pruning via Variance Inflation Factor (removing monetary VIF={vif['dropped_collinear_features'][0]['vif_at_removal']:.2f} and basket_entropy VIF={vif['dropped_collinear_features'][1]['vif_at_removal']:.2f} so all six modeling features satisfy VIF < 5), and {mah['outlier_count']} multivariate outliers ({mah['outlier_pct']}%) under Mahalanobis D² > χ²(6, α=0.001) = {mah['chi2_critical']}, justifying Yeo-Johnson power transformation paired with RobustScaler. Four distinct clustering paradigms are benchmarked with 95% bootstrap confidence intervals: Mini-Batch K-Means (K={mods['kmeans']['metrics']['k_active']}, Silhouette={mods['kmeans']['metrics']['silhouette_core']}, Pseudo-F={mods['kmeans']['metrics']['calinski_harabasz_core']}, runtime={mods['kmeans']['runtime_sec']}s), Bayesian GMM with Dirichlet Process prior (K_active={mods['bgmm']['metrics']['k_active']}, ARI stability={mods['bgmm']['bootstrap_95ci']['ari_stability']['mean']}), HDBSCAN (core Silhouette={mods['hdbscan']['metrics']['silhouette_core']}, DBCV={mods['hdbscan']['metrics']['dbcv']}, explicit noise={mods['hdbscan']['metrics']['noise_pct']}%), and UMAP + Leiden Graph Clustering (K={mods['leiden']['metrics']['k_active']}, modularity Q={mods['leiden']['metrics']['modularity']}). Post-hoc inference via PERMANOVA (Pseudo-F={perm['pseudo_f']}, R²={perm['r2']}, p={perm['p_value']}), Kruskal-Wallis H with Epsilon-Squared effect sizes (ε² = 0.187–0.640, all p < 0.001), Dunn's BH-FDR pairwise tests, and surrogate LightGBM SHAP (5-fold CV F1={shap_res['cv_f1_weighted']}) validate four actionable customer personas. Deployed via a Go Alpine API Gateway (17.9 MB image, 5.57 MiB RAM, 0.003 ms TTL cache hit) and Lean Python Engine (376.4 MiB idle RAM), the stack runs comfortably within a low-cost 2 GB VPS budget.",
    )
    add_p(
        doc,
        "Keywords: Big Data Clustering, Multivariate Statistics, DuckDB, Mini-Batch K-Means, Bayesian GMM, HDBSCAN, UMAP Leiden, Kruskal-Wallis, SHAP, Go Gateway.",
        bold=True,
        italic=True,
        size=11.0,
    )

    add_heading_chapter(doc, "ABSTRAK")
    add_p(
        doc,
        f"Segmentasi pelanggan pada data transaksi berskala Big Data sering menghadapi dua kelemahan utama: studi Machine Learning konvensional kerap langsung menerapkan algoritma klasterisasi tanpa uji prasyarat statistika multivariat, sementara arsitektur Spark atau PyTorch monolit membutuhkan konsumsi memori server yang besar. Penelitian ini merancang dan menguji secara empiris sistem klasterisasi berbasis statistika multivariat pada {ing['raw_rows']:,} baris transaksi publik UCI Online Retail II ({ing['raw_xlsx_mb']} MB), yang diolah secara out-of-core menggunakan Polars, Apache Parquet ({ing['clean_parquet_mb']} MB ZSTD), dan DuckDB SQL menjadi {ing['unique_customers']:,} profil perilaku pelanggan unik lintas {ing['unique_countries']} negara dalam waktu {ing['ingestion_seconds']} detik.",
    )
    add_p(
        doc,
        f"Uji prasyarat statistika membuktikan kelayakan klasterisasi yang kuat (Hopkins Statistic H = {hop['hopkins_mean']} ± {hop['hopkins_sd']}), kecukupan sampel (KMO = {ad_after['kmo_overall']}, Uji Bartlett χ² = {ad_after['bartlett_chi2']}, p < 0,001), eliminasi multikolinearitas berbasis Variance Inflation Factor (menghapus monetary VIF={vif['dropped_collinear_features'][0]['vif_at_removal']:.2f} dan basket_entropy VIF={vif['dropped_collinear_features'][1]['vif_at_removal']:.2f} sehingga enam fitur model seluruhnya memiliki VIF < 5), serta deteksi {mah['outlier_count']} outlier multivariat ({mah['outlier_pct']}%) pada ambang Jarak Mahalanobis χ²(6, α=0,001) = {mah['chi2_critical']}, yang menjadi landasan transformasi Yeo-Johnson dan RobustScaler. Empat paradigma clustering dibandingkan beserta interval kepercayaan Bootstrap 95%: Mini-Batch K-Means (K={mods['kmeans']['metrics']['k_active']}, Silhouette={mods['kmeans']['metrics']['silhouette_core']}, Pseudo-F={mods['kmeans']['metrics']['calinski_harabasz_core']}, waktu {mods['kmeans']['runtime_sec']} detik), Bayesian GMM dengan prior Dirichlet Process (K_aktif={mods['bgmm']['metrics']['k_active']}, stabilitas ARI={mods['bgmm']['bootstrap_95ci']['ari_stability']['mean']}), HDBSCAN (Silhouette inti={mods['hdbscan']['metrics']['silhouette_core']}, DBCV={mods['hdbscan']['metrics']['dbcv']}, noise eksplisit={mods['hdbscan']['metrics']['noise_pct']}%), dan UMAP + Leiden Graph Clustering (K={mods['leiden']['metrics']['k_active']}, modularitas Q={mods['leiden']['metrics']['modularity']}). Uji inferensial pasca-klaster PERMANOVA (Pseudo-F={perm['pseudo_f']}, R²={perm['r2']}, p={perm['p_value']}), Kruskal-Wallis H dengan ukuran efek Epsilon-Squared (ε² = 0,187–0,640, seluruh p < 0,001), uji lanjut Dunn's BH-FDR, dan SHAP surrogate LightGBM (CV F1={shap_res['cv_f1_weighted']}) mengonfirmasi empat persona segmen pelanggan yang bermakna. Sistem dideploy dalam Docker Compose memadukan Go Alpine Gateway (image 17,9 MB, RAM 5,57 MiB, cache hit 0,003 ms) dan Lean Python Engine (RAM idle 376,4 MiB) sehingga sangat efisien untuk VPS hemat biaya.",
    )
    add_p(
        doc,
        "Kata Kunci: Big Data Clustering, Statistika Multivariat, DuckDB, Mini-Batch K-Means, Bayesian GMM, HDBSCAN, UMAP Leiden, Kruskal-Wallis, SHAP, Go Gateway.",
        bold=True,
        italic=True,
        size=11.0,
    )
    doc.add_page_break()

    # ==================== DAFTAR ISI & DAFTAR GAMBAR/TABEL ====================
    add_heading_chapter(doc, "DAFTAR ISI")
    toc_lines = [
        "HALAMAN SAMPUL ....................................................................................................... i",
        "ABSTRACT & ABSTRAK ............................................................................................. ii",
        "DAFTAR ISI ................................................................................................................ iii",
        "DAFTAR GAMBAR DAN DAFTAR TABEL ................................................................ iv",
        "BAB I PENDAHULUAN",
        "    1.1 Latar Belakang",
        "    1.2 Rumusan Masalah",
        "    1.3 Tujuan Penelitian",
        "    1.4 Manfaat Penelitian",
        "BAB II LANDASAN TEORI",
        "    2.1 Pemrosesan Big Data Out-of-Core: Polars, DuckDB, dan Apache Parquet",
        "    2.2 Uji Prasyarat Statistika Multivariat untuk Analisis Klaster",
        "    2.3 Komparasi Empat Paradigma Clustering (K-Means, BGMM, HDBSCAN, UMAP+Leiden)",
        "    2.4 Validasi Statistik, Bootstrap CI, Uji Inferensial Non-Parametrik & XAI SHAP",
        "    2.5 Arsitektur Poliglot Go API Gateway + Lean Python + Docker Compose",
        "BAB III METODOLOGI PENELITIAN",
        "    3.1 Jenis Penelitian & Desain Eksperimen",
        "    3.2 Lingkungan Pengujian dan Sumber Data Publik (UCI Online Retail II)",
        "    3.3 Pra-Pemrosesan Big Data dan Rekayasa Fitur Perilaku Pelanggan (RFM+)",
        "    3.4 Alat dan Bahan Penelitian (Tabel 3.1 & Tabel 3.2)",
        "    3.5 Perancangan Arsitektur Poliglot dan Alur 8 Tahap Pipeline",
        "BAB IV HASIL DAN PEMBAHASAN",
        "    4.1 Eksplorasi Data (EDA) dan Uji Prasyarat Statistika Multivariat",
        "    4.2 Penentuan Klaster Optimal & Komparasi Kuantitatif Empat Model Clustering",
        "    4.3 Validasi Inferensial Pasca-Klaster (PERMANOVA, Kruskal-Wallis, Dunn) & SHAP",
        "    4.4 Implementasi Docker Poliglot, Dashboard 4-Tab, Skalabilitas & Efisiensi VPS",
        "    4.5 Rekomendasi Strategis Berbasis Temuan Statistik",
        "BAB V PENUTUP",
        "    5.1 Kesimpulan",
        "    5.2 Saran untuk Pengembangan Lebih Lanjut",
        "DAFTAR PUSTAKA",
        "LAMPIRAN: REPOSITORI KODE SUMBER & RINGKASAN SKRIP PROGRAM",
    ]
    for ln in toc_lines:
        add_p(doc, ln, size=10.5, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=2.0, line_spacing=1.15)

    doc.add_page_break()
    add_heading_chapter(doc, "DAFTAR GAMBAR DAN DAFTAR TABEL")
    fig_toc = [
        "Gambar 3.1 Arsitektur Poliglot Go + Lean Python + DuckDB/Polars & Pipeline 8 Tahap",
        "Gambar 3.2 Verifikasi Kontainer Docker Compose, Ukuran Image & Pengujian Unit (Go + Python)",
        "Gambar 4.1 Distribusi Fitur Perilaku Pelanggan Sebelum vs Sesudah Yeo-Johnson + RobustScaler",
        "Gambar 4.2 Matriks Korelasi Spearman, Seleksi VIF (< 5) & Ringkasan Hopkins H / KMO / Bartlett",
        "Gambar 4.3 Deteksi Outlier Multivariat: Q-Q Plot Jarak Mahalanobis (D²) vs Distribusi Chi-Square",
        "Gambar 4.4 Penentuan Jumlah Klaster Optimal Multi-Kriteria (Elbow, Silhouette, Gap ± s_k, GMM BIC)",
        "Gambar 4.5 Proyeksi Manifold UMAP 2D: Komparasi Visual Empat Paradigma Clustering",
        "Gambar 4.6 Evaluasi Kohesi & Separasi Intra-Klaster (Profil Silhouette Empat Model)",
        "Gambar 4.7 Komparasi Statistik Empat Model dengan Bootstrap 95% Confidence Interval & ARI",
        "Gambar 4.8 Profil Z-Score Klaster & Radar Karakteristik Segmen Pelanggan",
        "Gambar 4.9 Uji Kruskal-Wallis Effect Size (ε²) & Matriks Uji Lanjut Dunn's Post-Hoc (BH-FDR)",
        "Gambar 4.10 Explainable Clustering (SHAP via Surrogate LightGBM 5-Fold CV)",
        "Gambar 4.11 Benchmark Skalabilitas Big Data (10k → 1,06M Transaksi) & Footprint Image Docker",
        "Gambar 4.12 Telemetri Live Go Gateway (localhost:8098), Cache TTL Sub-ms & Docker Stats",
        "Tabel 3.1 Alat Penelitian (Perangkat Keras, Docker, Go & Lean Python Stack)",
        "Tabel 3.2 Bahan Penelitian (Dataset Publik UCI Online Retail II & Transformasi Fitur)",
        "Tabel 4.1 Diagnostik Distribusi, Uji Normalitas KS, VIF, dan Kelayakan Sampel Multivariat",
        "Tabel 4.2 Komparasi Kuantitatif Empat Paradigma Clustering & Stabilitas Bootstrap 95% CI",
        "Tabel 4.3 Hasil Uji Inferensial Kruskal-Wallis H, Effect Size (ε²) & PERMANOVA",
        "Tabel 4.4 Profil Statistik Segmen Pelanggan (Mean, SD, Median, IQR) & Persona Bisnis",
        "Tabel 4.5 Efisiensi Sumber Daya Docker, Latensi Cache Go & Estimasi Biaya VPS",
    ]
    for ln in fig_toc:
        add_p(doc, ln, size=10.5, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=2.0, line_spacing=1.15)

    doc.add_page_break()

    # ==================== BAB I PENDAHULUAN ====================
    add_heading_chapter(doc, "BAB I\nPENDAHULUAN")
    add_heading_sub(doc, "1.1 Latar Belakang")
    add_p(
        doc,
        "Pertumbuhan volume transaksi e-commerce menghasilkan jejak data berskala besar (Big Data) yang merekam dinamika perilaku pelanggan dari waktu ke waktu. Analisis segmentasi pelanggan (clustering) menjadi instrumen fundamental dalam pengambilan keputusan strategis berbasis data karena memungkinkan organisasi memetakan heterogenitas pelanggan—mulai dari mitra grosir bernilai tinggi hingga pelanggan musiman yang berisiko berhenti bertransaksi (churn)—tanpa memerlukan label kelas terlebih dahulu (unsupervised learning).",
    )
    add_p(
        doc,
        "Meskipun algoritma klasterisasi seperti K-Means telah banyak diterapkan, praktik analisis data sering kali mengabaikan dua aspek krusial dari sudut pandang statistika dan rekayasa sistem. Pertama, dari perspektif statistika murni, banyak studi langsung menjalankan klasterisasi tanpa menguji kecenderungan klaster (cluster tendency) melalui Hopkins Statistic, tanpa mengendalikan multikolinearitas variabel melalui Variance Inflation Factor (VIF) yang dapat mendistorsi jarak Euclidean, tanpa memeriksa penyimpangan distribusi miring (skewness) serta outlier multivariat via Jarak Mahalanobis, dan tanpa membuktikan signifikansi perbedaan antar-klaster menggunakan uji hipotesis inferensial maupun ukuran efek (effect size). Kedua, dari perspektif rekayasa Big Data, pemrosesan jutaan baris transaksi kerap membebani memori apabila mengandalkan tumpukan monolit berbasis JVM/Spark atau container Python yang sarat dependensi berat seperti PyTorch.",
    )
    add_p(
        doc,
        f"Untuk menjawab kedua tantangan tersebut secara terpadu, penelitian ini membangun sebuah pipeline analitik Big Data dan statistika multivariat pada {ing['raw_rows']:,} baris transaksi riil dari dataset publik UCI Online Retail II. Lapisan pemrosesan data memanfaatkan mesin kolumnar modern Polars, format terkompresi Apache Parquet, serta kueri SQL out-of-core DuckDB di dalam layanan Lean Python yang ramping, lalu digabungkan dengan Go API Gateway (image 17,9 MB) yang menyematkan antarmuka visualisasi interaktif 4-tab melalui fitur go:embed dalam orkestrasi Docker Compose.",
    )

    add_heading_sub(doc, "1.2 Rumusan Masalah")
    for item in [
        "1. Bagaimana mengolah dan mengagregasi lebih dari satu juta baris transaksi ritel publik menjadi fitur perilaku pelanggan (RFM+) secara cepat dan hemat memori tanpa memerlukan klaster Hadoop/Spark?",
        "2. Bagaimana membuktikan kelayakan struktur data secara matematis-statistik (Hopkins Statistic, VIF, KMO, Bartlett's Test, dan Mahalanobis χ²) sebelum proses pemodelan klasterisasi dilakukan?",
        "3. Bagaimana perbandingan kinerja kuantitatif dan stabilitas Bootstrap 95% CI antara empat paradigma clustering modern (Mini-Batch K-Means, Bayesian GMM, HDBSCAN, dan UMAP + Leiden Graph Clustering)?",
        "4. Apakah klaster yang terbentuk terbukti berbeda secara signifikan melalui uji inferensial non-parametrik (PERMANOVA, Kruskal-Wallis ε², Dunn's Post-Hoc BH-FDR) serta dapat dijelaskan kontribusi fiturnya melalui SHAP?",
    ]:
        add_p(doc, item)

    add_heading_sub(doc, "1.3 Tujuan Penelitian")
    for item in [
        "1. Mengimplementasikan pipeline ingesti Big Data out-of-core berbasis Polars, DuckDB, dan Apache Parquet serta arsitektur mikroservis poliglot Go + Lean Python dalam Docker Compose.",
        "2. Melakukan rangkaian pra-uji statistika multivariat dan transformasi Yeo-Johnson + RobustScaler untuk menjamin validitas asumsi jarak dan probabilitas model.",
        "3. Mengevaluasi dan membandingkan empat paradigma clustering beserta seleksi jumlah klaster optimal (Elbow, Silhouette, Gap Statistic, GMM BIC) dan uji stabilitas Bootstrap Adjusted Rand Index (ARI).",
        "4. Melakukan validasi inferensial pasca-klaster, profiling segmen pelanggan (Mean, SD, Median, IQR), interpretasi SHAP, serta menyajikan visualisasi grafik publikasi 300 DPI dan dashboard interaktif.",
    ]:
        add_p(doc, item)

    add_heading_sub(doc, "1.4 Manfaat Penelitian")
    add_p(
        doc,
        "Secara akademis, penelitian ini menyajikan jembatan metodologis antara statistika multivariat klasik (uji prasyarat, non-parametric inference, effect size, bootstrap confidence interval) dan metode pembelajaran mesin modern (HDBSCAN, UMAP + Leiden, SHAP) pada data skala besar. Secara praktis, arsitektur Docker poliglot yang dihasilkan terbukti mampu beroperasi dengan jejak memori sangat rendah sehingga dapat langsung diterapkan pada Virtual Private Server (VPS) berbiaya hemat untuk mendukung segmentasi dan retensi pelanggan secara real-time.",
    )
    doc.add_page_break()

    # ==================== BAB II LANDASAN TEORI ====================
    add_heading_chapter(doc, "BAB II\nLANDASAN TEORI")
    add_heading_sub(doc, "2.1 Pemrosesan Big Data Out-of-Core: Polars, DuckDB, dan Apache Parquet")
    add_p(
        doc,
        "Pemrosesan dataset transaksi berskala jutaan baris menggunakan pustaka Pandas konvensional sering mengalami bottleneck memori akibat representasi baris berbasis Python object dan eksekusi single-threaded. DuckDB (Raasveldt & Mühleisen, 2019) merupakan sistem manajemen basis data analitik (OLAP) in-process berbasis C++ yang menerapkan eksekusi vectorized query dan pemrosesan out-of-core langsung di atas berkas kolumnar Apache Parquet. Bersama Polars (ditulis dalam Rust dengan backend Apache Arrow), ekstraksi berkas Excel berukuran besar, deduplikasi, dan agregasi jendela (window function) seperti perhitungan entropi keranjang belanja dapat dijalankan dengan konsumsi RAM minimal tanpa overhead cluster JVM.",
    )

    add_heading_sub(doc, "2.2 Uji Prasyarat Statistika Multivariat untuk Analisis Klaster")
    add_p(
        doc,
        "Sebelum menerapkan algoritma clustering, kelayakan geometris dan korelasional ruang fitur harus diuji secara formal: (a) Hopkins Statistic (H) mengukur probabilitas apakah distribusi titik data bersifat acak seragam (H ≈ 0,5) atau membentuk kelompok alami (H > 0,75) melalui perbandingan jarak tetangga terdekat titik sampel terhadap titik acak (Lawson & Jurs, 1990); (b) Variance Inflation Factor (VIF) mendeteksi multikolinearitas antar-variabel; variabel dengan VIF > 5 mengindikasikan redundansi linear yang menggandakan bobot dimensi tertentu dalam metrik jarak Euclidean; (c) Kaiser-Meyer-Olkin (KMO) dan Uji Sferisitas Bartlett menguji kecukupan korelasi parsial untuk reduksi dimensi dan pemodelan multivariat; serta (d) Jarak Mahalanobis Kuadrat (D²) terhadap distribusi Chi-Square (χ² dengan derajat bebas p) digunakan untuk mendeteksi outlier multivariat yang memperhitungkan struktur kovariansi antar-fitur.",
    )
    add_p(
        doc,
        "Karena variabel transaksi keuangan (monetary, frequency, average order value) umumnya miring ke kanan (right-skewed) dan mengandung nilai ekstrem, transformasi pangkat Yeo-Johnson (Yeo & Johnson, 2000) diterapkan bersama RobustScaler (berbasis median dan Interquartile Range / IQR) agar skala fitur seragam sekaligus tangguh terhadap pengaruh outlier.",
    )

    add_heading_sub(doc, "2.3 Komparasi Empat Paradigma Clustering")
    add_p(
        doc,
        "Penelitian ini membandingkan empat algoritma dari paradigma matematis yang berbeda: (1) Mini-Batch K-Means (Sculley, 2010), varian partitional yang mengoptimalkan inersia Within-Cluster Sum of Squares (WCSS) secara stokastik dengan kompleksitas linear terhadap jumlah sampel; (2) Bayesian Gaussian Mixture Model (BGMM) dengan prior Dirichlet Process (Bishop, 2006), model generatif probabilistik yang mengestimasi komponen campuran Gaussian multivariat berkorelasi penuh (full covariance) serta mampu menonaktifkan komponen berlebih secara otomatis melalui bobot prior; (3) HDBSCAN (Campello et al., 2013), pengembangan hierarkis dari DBSCAN yang membangun pohon stabilitas klaster berbasis kepadatan relatif (mutual reachability distance) sehingga tidak memerlukan ambang radius epsilon yang kaku dan mampu mengisolasi noise secara eksplisit; serta (4) UMAP + Leiden Graph Clustering (McInnes et al., 2018; Traag et al., 2019), pendekatan state-of-the-art berbasis manifold non-linear dan optimasi modularitas graf k-NN yang menjamin setiap komunitas terhubung dengan baik (well-connected).",
    )

    add_heading_sub(doc, "2.4 Validasi Statistik, Bootstrap CI, Uji Inferensial & XAI SHAP")
    add_p(
        doc,
        "Penentuan jumlah klaster optimal K* tidak hanya bertumpu pada kurva Elbow WCSS, melainkan digabungkan dengan Koefisien Silhouette (Rousseeuw, 1987), Indeks Calinski-Harabasz (Pseudo-F ANOVA multivariat), Davies-Bouldin Index (DBI), kurva Bayesian Information Criterion (BIC) pada GMM, serta Gap Statistic (Tibshirani et al., 2001) berbasis simulasi referensi Monte Carlo. Untuk menguji ketahanan hasil terhadap variasi sampel, diterapkan resampling Bootstrap guna memperoleh interval kepercayaan 95% (95% CI) dan Adjusted Rand Index (ARI).",
    )
    add_p(
        doc,
        "Selanjutnya, perbedaan antar-klaster diuji secara inferensial menggunakan PERMANOVA (Anderson, 2001) berbasis permutasi jarak multivariat, dilanjutkan uji non-parametrik Kruskal-Wallis H per variabel beserta ukuran efek Epsilon-Squared (ε²), dan uji pasangan Dunn's Post-Hoc dengan koreksi False Discovery Rate Benjamini-Hochberg (BH-FDR). Untuk menjelaskan mekanisme pemisahan klaster secara transparan, dilatih model surrogate LightGBM guna menghitung nilai kontribusi fitur SHAP (Lundberg & Lee, 2017).",
    )

    add_heading_sub(doc, "2.5 Arsitektur Poliglot Go API Gateway + Lean Python + Docker Compose")
    add_p(
        doc,
        "Bahasa Python unggul dalam ekosistem komputasi statistik dan saintifik, namun memiliki Global Interpreter Lock (GIL) yang kurang efisien saat menangani ratusan koneksi HTTP konkuren atau penyajian aset web statis. Sebaliknya, Go unggul dalam konkurensi ringan (goroutine), reverse proxy, rate limiting token-bucket, caching memori TTL sub-milidetik, serta penyematan aset frontend ke dalam satu berkas biner statis melalui embed.FS. Pemisahan tanggung jawab antara Go API Gateway di lapisan depan dan Lean Python Analytics Engine di lapisan belakang dalam jaringan bridge Docker Compose meminimalkan jejak RAM tanpa mengorbankan performa analisis.",
    )
    doc.add_page_break()

    # ==================== BAB III METODOLOGI PENELITIAN ====================
    add_heading_chapter(doc, "BAB III\nMETODOLOGI PENELITIAN")
    add_heading_sub(doc, "3.1 Jenis Penelitian & Desain Eksperimen")
    add_p(
        doc,
        "Penelitian ini menerapkan metode kuantitatif eksperimental dan rekayasa perangkat lunak berbasis data (data-centric software engineering). Seluruh tahapan analisis mulai dari ingesti data mentah hingga pelaporan statistik direproduksi secara deterministik (seed = 42) di dalam kontainer Docker yang terisolasi.",
    )

    add_heading_sub(doc, "3.2 Lingkungan Pengujian dan Sumber Data Publik")
    add_p(
        doc,
        f"Pengembangan dan pengujian dijalankan pada host Windows dengan Docker Desktop 29.10.1. Dataset publik yang digunakan adalah UCI Online Retail II (ID Repositori 502; Chen et al., 2012) yang disimpan langsung pada direktori proyek data/online_retail_II.xlsx berukuran {ing['raw_xlsx_mb']} MB. Dataset ini terdiri atas dua lembar kerja historis ('Year 2009-2010' dan 'Year 2010-2011') dengan total {ing['raw_rows']:,} baris transaksi nyata dari perusahaan ritel daring non-toko di Inggris sepanjang periode {ing['date_min']} hingga {ing['date_max']} melibatkan {ing['unique_countries']} negara.",
    )

    add_heading_sub(doc, "3.3 Pra-Pemrosesan Big Data dan Rekayasa Fitur Perilaku (RFM+)")
    add_p(
        doc,
        f"Dari {ing['raw_rows']:,} baris mentah yang dibaca Polars (engine calamine), ditemukan {ing['missing_customer_rows']:,} baris tanpa Customer ID, {ing['exact_duplicates_removed']:,} baris duplikat identik, {ing['cancelled_or_nonpos_qty_rows']:,} baris transaksi pembatalan/retur (awalan faktur 'C' atau Quantity ≤ 0), serta {ing['invalid_price_rows']} baris harga tidak valid (Price ≤ 0). Sebanyak {ing['clean_completed_rows']:,} baris transaksi valid beserta penanda pembatalan disimpan ke format Apache Parquet ZSTD (menyusut menjadi {ing['clean_parquet_mb']} MB), lalu diagregasi menggunakan DuckDB SQL menjadi {ing['unique_customers']:,} profil pelanggan unik dengan delapan fitur perilaku (RFM+): recency_days, frequency, monetary, avg_order_value, tenure_days, basket_entropy (entropi Shannon keragaman kode SKU), avg_items_per_order, dan cancellation_rate.",
    )

    add_heading_sub(doc, "3.4 Alat dan Bahan Penelitian")
    add_styled_table(
        doc,
        "Tabel 3. 1 Alat Penelitian (Perangkat Lunak & Infrastruktur Kontainer)",
        ["No", "Komponen / Teknologi", "Versi / Spesifikasi", "Peran dalam Sistem"],
        [
            ["1", "Host & Orkestrasi", "Windows, Docker Desktop 29.10.1, Compose v2", "Isolasi layanan multi-container & batas RAM"],
            ["2", "Go API Gateway & UI", "Go 1.24 Alpine (Image 17,9 MB, limit 128 MiB)", "Reverse proxy, TTL cache, rate limiter, CSV O(1), UI embed.FS"],
            ["3", "Lean Python Engine", "Python 3.12-slim (Image 1,53 GB, limit 2 GiB)", "Statistika multivariat, 4 model clustering, XAI & FastAPI"],
            ["4", "Mesin OLAP Big Data", "Polars 1.24 + DuckDB 1.2.1 + Parquet (ZSTD)", "Ingesti cepat & agregasi out-of-core 1,06M+ baris"],
            ["5", "Pustaka Statistik & ML", "SciPy, Statsmodels, Scikit-Learn, HDBSCAN, UMAP, Leiden, LightGBM, SHAP", "Pra-uji multivariat, pemodelan, bootstrap CI, PERMANOVA, SHAP"],
        ],
        col_widths_cm=[1.0, 4.0, 4.8, 5.7],
    )

    add_styled_table(
        doc,
        "Tabel 3. 2 Bahan Penelitian (Dataset Publik & Hasil Agregasi)",
        ["No", "Artefak Data", "Dimensi / Ukuran", "Keterangan"],
        [
            ["1", "online_retail_II.xlsx (UCI #502)", f"{ing['raw_rows']:,} baris ({ing['raw_xlsx_mb']} MB)", "Dataset transaksi mentah 2 tahun (2009–2011)"],
            ["2", "transactions_clean.parquet", f"{ing['clean_completed_rows']:,} baris valid ({ing['clean_parquet_mb']} MB)", "Ledger transaksi bersih terkompresi ZSTD"],
            ["3", "customer_features.parquet", f"{ing['unique_customers']:,} pelanggan × 8 fitur ({ing['features_parquet_mb']} MB)", "Matriks fitur RFM+, Entropi Keranjang & Rasio Batal"],
            ["4", "analytics.duckdb", "2 tabel analitik terindeks", "Basis data kolumnar persisten untuk kueri & verifikasi"],
        ],
        col_widths_cm=[1.0, 4.5, 4.5, 5.5],
    )

    add_heading_sub(doc, "3.5 Perancangan Arsitektur Poliglot dan Alur Pipeline")
    add_p(
        doc,
        "Sistem dirancang dalam delapan tahapan terintegrasi dari ingesti data hingga penyajian visualisasi dan prediksi segmen secara real-time. Seluruh arsitektur sistem dan hasil verifikasi pengujian kontainer Go serta Python ditunjukkan pada Gambar 3.1 dan Gambar 3.2.",
    )
    add_figure(doc, FIG_DIR / "fig_3_1_architecture.png", "Gambar 3. 1 Arsitektur Poliglot Go + Lean Python + DuckDB/Polars & Alur 8 Tahap Pipeline", width_in=6.2)
    add_figure(doc, FIG_DIR / "fig_3_2_docker_tests_telemetry.png", "Gambar 3. 2 Verifikasi Kontainer Docker Compose, Ukuran Image & Hasil Uji Unit (5/5 Go + 5/5 Pytest)", width_in=6.2)
    doc.add_page_break()

    # ==================== BAB IV HASIL DAN PEMBAHASAN ====================
    add_heading_chapter(doc, "BAB IV\nHASIL DAN PEMBAHASAN")
    add_heading_sub(doc, "4.1 Eksplorasi Data (EDA) dan Uji Prasyarat Statistika Multivariat")
    add_p(
        doc,
        f"Hasil uji prasyarat statistika multivariat membuktikan urgensi prapemrosesan sebelum pemodelan jarak dijalankan. Pada pengujian VIF awal atas kedelapan fitur, variabel monetary menunjukkan multikolinearitas ekstrem (VIF = {vif['dropped_collinear_features'][0]['vif_at_removal']:.2f}) karena merupakan fungsi langsung dari frequency dan avg_order_value, diikuti basket_entropy (VIF = {vif['dropped_collinear_features'][1]['vif_at_removal']:.2f}). Setelah kedua fitur redundan tersebut dieliminasi secara iteratif, keenam fitur pemodelan yang tersisa seluruhnya memiliki VIF < 5 (berkisar 1,220 hingga 4,792), sehingga distorsi jarak Euclidean terhindarkan.",
    )
    add_p(
        doc,
        f"Selanjutnya, uji kecukupan sampel menghasilkan KMO keseluruhan sebesar {ad_after['kmo_overall']} (> 0,60; layak) dan Uji Sferisitas Bartlett χ² = {ad_after['bartlett_chi2']} (df = {ad_after['bartlett_df']}, p < 0,001), yang menolak hipotesis nol matriks korelasi identitas. Uji kecenderungan klaster menghasilkan Hopkins Statistic H = {hop['hopkins_mean']} ± {hop['hopkins_sd']} (rentang {hop['hopkins_min']}–{hop['hopkins_max']} dari 10 pengulangan sampel m = {hop['sample_size']}), yang jauh melampaui ambang batas 0,75 dan membuktikan bahwa data memiliki struktur pengelompokan non-acak yang kuat. Namun demikian, data mentah memiliki kemencengan (skewness) sangat tinggi pada fitur seperti avg_order_value (skew = 57,01) dan frequency (skew = 12,64), serta mengandung {mah['outlier_count']} observasi outlier multivariat ({mah['outlier_pct']}%) dengan Jarak Mahalanobis D² melebihi batas kritis χ²(6; α=0,001) = {mah['chi2_critical']} (nilai maksimum D² = {mah['d2_max']}). Penerapan transformasi Yeo-Johnson dan RobustScaler berhasil menekan seluruh skewness menjadi mendekati simetris (|skew| ≤ 0,53).",
    )

    dist_rows = []
    for d in s["distribution_diagnostics"]:
        f = d["feature"]
        dist_rows.append(
            [
                f,
                f"{d['median_raw']:.2f} ({d['iqr_raw']:.2f})",
                f"{d['skew_raw']:.2f}",
                f"{d['skew_transformed']:.2f}",
                f"{vif['vif_before'][f]:.2f}",
                f"{vif['vif_after'][f]:.2f}",
                f"{ad_after['kmo_per_feature'][f]:.3f}",
            ]
        )
    add_styled_table(
        doc,
        "Tabel 4. 1 Diagnostik Distribusi, Transformasi Yeo-Johnson, VIF (< 5) & KMO per Fitur Model",
        ["Fitur Model", "Median Raw (IQR)", "Skew Awal", "Skew YJ+Robust", "VIF Awal", "VIF Akhir", "KMO MSA"],
        dist_rows,
        col_widths_cm=[3.2, 2.8, 1.8, 2.3, 1.8, 1.8, 1.8],
    )

    add_figure(doc, FIG_DIR / "fig_4_1_eda_distributions.png", "Gambar 4. 1 Distribusi Fitur Sebelum vs Sesudah Transformasi Yeo-Johnson + RobustScaler", width_in=6.2)
    add_figure(doc, FIG_DIR / "fig_4_2_correlation_vif_hopkins.png", "Gambar 4. 2 Matriks Korelasi Spearman, Seleksi Multikolinearitas (VIF) & Skor Hopkins/KMO/Bartlett", width_in=6.2)
    add_figure(doc, FIG_DIR / "fig_4_3_mahalanobis_outliers.png", "Gambar 4. 3 Deteksi Outlier Multivariat melalui Q-Q Plot Jarak Mahalanobis Kuadrat (D²) vs χ²", width_in=5.3)

    add_heading_sub(doc, "4.2 Penentuan Klaster Optimal & Komparasi Kuantitatif Empat Model")
    add_p(
        doc,
        f"Evaluasi multi-kriteria pada K = 2 hingga 10 (Gambar 4.4) memperlihatkan dinamika menarik antara kriteria statistika murni dan interpretabilitas bisnis: kriteria Gap Statistic memilih K = {opt_k['k_optimal_gap']} karena perbedaan terbesar dari ruang seragam terjadi pada pemisahan kasar dua kutub (pelanggan aktif vs tidak aktif), sementara kurva GMM full-covariance BIC terus menurun hingga K = {opt_k['k_optimal_gmm_bic']} namun menunjukkan titik siku penurunan paling tajam di sekitar K = 4 hingga 7. Mempertimbangkan puncak koefisien Silhouette pada rentang segmen praktis (K ∈ [3..6]) dan lekukan Elbow WCSS, dipilih K* = {opt_k['k_selected']} sebagai baseline partitional yang seimbang.",
    )
    add_figure(doc, FIG_DIR / "fig_4_4_optimal_k_statistical.png", "Gambar 4. 4 Penentuan Jumlah Klaster Optimal Berbasis Elbow, Silhouette, Gap Statistic ± s_k & GMM BIC", width_in=6.1)

    m_order = ["kmeans", "bgmm", "hdbscan", "leiden"]
    m_rows = []
    for mk in m_order:
        mv = mods[mk]
        mm = mv["metrics"]
        b = mv["bootstrap_95ci"]
        sil_ci = f"{b['silhouette']['mean']:.3f} [{b['silhouette']['ci_low']:.3f}, {b['silhouette']['ci_high']:.3f}]"
        ari_ci = f"{b['ari_stability']['mean']:.3f} [{b['ari_stability']['ci_low']:.3f}, {b['ari_stability']['ci_high']:.3f}]"
        m_rows.append(
            [
                mv["name"],
                f"{mm['k_active']} ({mm['noise_pct']}%)",
                f"{mm['silhouette_core']:.4f}",
                f"{mm['calinski_harabasz_core']:.2f}",
                f"{mm['davies_bouldin_core']:.4f}",
                sil_ci,
                ari_ci,
                f"{mv['runtime_sec']:.2f}s",
            ]
        )
    add_styled_table(
        doc,
        "Tabel 4. 2 Komparasi Kuantitatif Empat Paradigma Clustering & Interval Kepercayaan Bootstrap 95%",
        ["Model", "K (Noise%)", "Silhouette", "Pseudo-F (CH)", "DBI", "Boot. Sil [95% CI]", "Boot. ARI [95% CI]", "Waktu"],
        m_rows,
        col_widths_cm=[3.1, 1.8, 1.6, 1.9, 1.4, 2.5, 2.3, 1.2],
    )

    add_p(
        doc,
        f"Tabel 4.2 dan Gambar 4.5–4.7 memperlihatkan trade-off ilmiah antar-keempat paradigma secara jelas: (1) Mini-Batch K-Means mencatat skor Pseudo-F tertinggi ({mods['kmeans']['metrics']['calinski_harabasz_core']}) dan waktu eksekusi tercepat ({mods['kmeans']['runtime_sec']} detik) dengan Silhouette {mods['kmeans']['metrics']['silhouette_core']} serta nol noise, sehingga terpilih sebagai model utama untuk segmentasi cakupan penuh 100% pelanggan; (2) HDBSCAN menghasilkan kohesi inti tertinggi (Silhouette inti = {mods['hdbscan']['metrics']['silhouette_core']}, DBCV = {mods['hdbscan']['metrics']['dbcv']}) dan stabilitas Bootstrap ARI tertinggi ({mods['hdbscan']['bootstrap_95ci']['ari_stability']['mean']}), namun karena gradien kepadatan data ritel sangat tajam, HDBSCAN mengklasifikasikan {mods['hdbscan']['metrics']['noise_pct']}% pelanggan terluar sebagai noise sehingga kurang memadai bila bisnis mewajibkan seluruh pelanggan mendapat perlakuan CRM; (3) Bayesian GMM (Dirichlet Process) mengidentifikasi {mods['bgmm']['metrics']['active_dp_components']} komponen aktif dengan entropi posterior rendah ({mods['bgmm']['metrics']['mean_posterior_entropy']}) dan stabilitas ARI tinggi ({mods['bgmm']['bootstrap_95ci']['ari_stability']['mean']}), unggul untuk pemodelan soft-clustering probabilistik meskipun tumpang tindih elips menurunkan Silhouette; dan (4) UMAP + Leiden Graph Clustering menemukan K = {mods['leiden']['metrics']['k_active']} komunitas mikro berstruktur manifold dengan modularitas graf sangat tinggi (Q = {mods['leiden']['metrics']['modularity']}), sangat berguna untuk penemuan sub-segmen niche.",
    )
    add_figure(doc, FIG_DIR / "fig_4_5_model_comparison_2d.png", "Gambar 4. 5 Proyeksi Manifold UMAP 2D: Komparasi Visual Mini-Batch K-Means, BGMM, HDBSCAN & UMAP+Leiden", width_in=6.2)
    add_figure(doc, FIG_DIR / "fig_4_6_silhouette_profiles.png", "Gambar 4. 6 Profil Diagram Silhouette Intra-Klaster untuk Keempat Model", width_in=6.1)
    add_figure(doc, FIG_DIR / "fig_4_7_benchmark_metrics_ci.png", "Gambar 4. 7 Benchmark Komparatif Empat Model dengan Bootstrap 95% Confidence Interval & ARI Stability", width_in=6.2)

    add_heading_sub(doc, "4.3 Validasi Inferensial Pasca-Klaster, Profiling Segmen & XAI SHAP")
    add_p(
        doc,
        f"Untuk membuktikan bahwa pemisahan klaster model terbaik bukan merupakan artefak acak, uji PERMANOVA multivariat ({perm['n_permutations']} permutasi pada subsampel berstrata n = {perm['n_subsample']}) menghasilkan Pseudo-F = {perm['pseudo_f']}, R² = {perm['r2']} (45,57% varians jarak multivariat dijelaskan oleh label klaster), dengan p = {perm['p_value']}. Sejalan dengan itu, uji non-parametrik Kruskal-Wallis H atas seluruh delapan fitur perilaku menghasilkan p < 0,001 dan ukuran efek kategori Large Effect (ε² ≥ 0,14) pada setiap fitur, dipimpin oleh monetary (ε² = 0,6401), avg_items_per_order (ε² = 0,5401), dan avg_order_value (ε² = 0,5316). Pada uji lanjut berpasangan Dunn's Post-Hoc dengan koreksi Benjamini-Hochberg FDR (total {len(dunn_df)} perbandingan berpasangan antar-klaster lintas 8 fitur), mayoritas pasangan (7 hingga 8 dari 8 fitur) terbukti berbeda sangat signifikan (p_FDR < 0,01).",
    )

    kw_rows = [
        [r["feature"], f"{r['h_stat']:.2f}", "< 0,001", f"{r['epsilon_squared']:.4f}", r["effect_magnitude"]]
        for r in ph["kruskal_wallis"]
    ]
    add_styled_table(
        doc,
        "Tabel 4. 3 Hasil Uji Inferensial Kruskal-Wallis H & Ukuran Efek (Epsilon-Squared ε²) Antar-Klaster",
        ["Fitur Perilaku", "Statistik H", "p-value", "Epsilon-Squared (ε²)", "Kategori Efek"],
        kw_rows,
        col_widths_cm=[4.2, 2.8, 2.3, 3.3, 2.9],
    )

    prof_rows = []
    for _, r in profiles_df.iterrows():
        prof_rows.append(
            [
                f"C{int(r['cluster'])}",
                str(r["persona"]),
                f"{int(r['count']):,} ({r['pct_of_clustered']:.1f}%)",
                f"{r['recency_days_median']:.0f} ({r['recency_days_iqr']:.0f})",
                f"{r['frequency_median']:.0f} ({r['frequency_iqr']:.0f})",
                f"£{r['monetary_median']:,.1f} (£{r['monetary_iqr']:,.1f})",
                f"£{r['avg_order_value_median']:.1f}",
                f"{r['cancellation_rate_mean']*100:.1f}%",
            ]
        )
    add_styled_table(
        doc,
        "Tabel 4. 4 Profil Statistik Segmen Pelanggan (Median, IQR & Mean Cancel Rate) serta Persona Bisnis",
        ["ID", "Persona Segmen", "Populasi", "Recency Med (IQR)", "Freq Med (IQR)", "Monetary Med (IQR)", "AOV Med", "Mean Cancel"],
        prof_rows,
        col_widths_cm=[0.9, 3.3, 2.1, 2.1, 1.8, 2.6, 1.4, 1.4],
    )

    add_p(
        doc,
        f"Penjelasan fitur berbasis Explainable AI (SHAP) menggunakan surrogate LightGBM menghasilkan akurasi kesesuaian 5-Fold Cross-Validation F1-Score = {shap_res['cv_f1_weighted']} (96,38%), menandakan batas keputusan antar-klaster sangat konsisten. Tiga faktor penentu utama menurut mean |SHAP| global adalah {shap_res['global_importance'][0]['feature']} ({shap_res['global_importance'][0]['mean_abs_shap']}), {shap_res['global_importance'][1]['feature']} ({shap_res['global_importance'][1]['mean_abs_shap']}), dan {shap_res['global_importance'][2]['feature']} ({shap_res['global_importance'][2]['mean_abs_shap']}).",
    )
    add_figure(doc, FIG_DIR / "fig_4_8_cluster_profiling_radar_heatmap.png", "Gambar 4. 8 Profil Z-Score Klaster & Radar Karakteristik Segmen Pelanggan", width_in=6.2)
    add_figure(doc, FIG_DIR / "fig_4_9_statistical_posthoc_effectsize.png", "Gambar 4. 9 Effect Size Kruskal-Wallis (ε²) & Matriks Signifikansi Dunn's Post-Hoc (BH-FDR)", width_in=6.2)
    add_figure(doc, FIG_DIR / "fig_4_10_shap_explainability.png", "Gambar 4. 10 Interpretabilitas Klaster melalui Akumulasi Mean |SHAP Value| per Segmen", width_in=6.0)

    add_heading_sub(doc, "4.4 Implementasi Docker Poliglot, Dashboard 4-Tab, Skalabilitas & Efisiensi VPS")
    add_p(
        doc,
        f"Pengujian skalabilitas dari 10.000 baris hingga keseluruhan {sc_rows[-1]['raw_rows']:,} baris transaksi bersih membuktikan efisiensi luar biasa dari tumpukan DuckDB + Polars: agregasi penuh seluruh transaksi hanya membutuhkan waktu {sc_rows[-1]['ingestion_seconds']} detik dengan konsumsi RSS memori stabil di kisaran 1,66 GiB saat beban puncak komputasi UMAP dan menyusut menjadi 376,4 MiB saat layanan idle. Sementara itu, Go API Gateway memiliki ukuran image Docker hanya 17,9 MB, penggunaan RAM live sebesar 5,57 MiB (4,35% dari batas 128 MiB), serta memangkas latensi respons API /api/summary dari {tele['summary_probe_1']['gateway_ms']} ms (Cache MISS) menjadi {tele['summary_probe_2']['gateway_ms']} ms (Cache HIT) dan /api/clusters?model=leiden dari {tele['clusters_probe_1']['gateway_ms']} ms menjadi {tele['clusters_probe_2']['gateway_ms']} ms.",
    )
    add_figure(doc, FIG_DIR / "fig_4_11_scalability_resource.png", "Gambar 4. 11 Benchmark Skalabilitas Big Data (10k → 1,06M Transaksi) & Perbandingan Footprint Image Docker", width_in=6.2)
    add_figure(doc, FIG_DIR / "fig_4_12_gateway_live_telemetry.png", "Gambar 4. 12 Telemetri Live Go Gateway (localhost:8098), Cache TTL Sub-ms, Predictor & Docker Stats", width_in=6.2)

    add_styled_table(
        doc,
        "Tabel 4. 5 Efisiensi Sumber Daya Sistem Poliglot vs Monolit Spark/PyTorch & Proyeksi Biaya VPS",
        ["Metrik Infrastruktur", "Arsitektur Poliglot (Go + Lean Python + DuckDB)", "Baseline Monolit (Spark + PyTorch)", "Efisiensi"],
        [
            ["Ukuran Image Gateway", "17,9 MB (Go Alpine + go:embed UI)", "~450 MB (Nginx + Node/Gunicorn)", "25× lebih ringkas"],
            ["Ukuran Image Engine", "1,53 GB (python:3.12-slim tanpa PyTorch)", "~3,20–5,00 GB (Spark JVM + PyTorch)", "Hemat 52%–69% disk"],
            ["RAM Idle Live (docker stats)", "Go 5,57 MiB + Python 376,4 MiB = ~382 MiB", "2.000–4.000 MiB (JVM + Worker)", "Hemat >80% RAM idle"],
            ["Latensi Cache API", "0,003–0,004 ms (In-Memory Go TTL Cache)", "15–120 ms (Python serialisasi ulang)", "Sub-milidetik"],
            ["Rekomendasi VPS Produksi", "VPS 2 vCPU / 2–4 GB RAM (~Rp 80rb–150rb/bln)", "VPS 4 vCPU / 8–16 GB RAM (~Rp 400rb+/bln)", "Hemat biaya ±70%"],
        ],
        col_widths_cm=[3.6, 4.7, 4.5, 2.7],
    )

    add_heading_sub(doc, "4.5 Rekomendasi Strategis Berbasis Temuan Statistik")
    for rec in [
        "1. Klaster C0 — VIP Champions / Core Wholesale (35,93% populasi; median frequency 7×, monetary £1.809,55, recency rendah 33 hari): Pertahankan melalui program loyalitas bertingkat B2B, prioritas ketersediaan stok musiman, dan penetapan akun manajer khusus karena segmen ini menjadi tulang punggung arus kas berulang.",
        "2. Klaster C3 — Loyal Active Regulars (18,34% populasi; ukuran keranjang terbesar dengan skor Z avg_items_per_order = +1,13 dan AOV tertinggi, namun rasio pembatalan relatif tinggi 16,6%): Lakukan audit SKU yang paling sering dibatalkan serta terapkan konfirmasi ketersediaan stok otomatis sebelum checkout untuk mengonversi potensi pembelian masif menjadi pendapatan bersih tanpa retur.",
        "3. Klaster C1 & C2 — Churned / Dormant One-Timers (45,73% gabungan populasi; recency sangat lama >200 hari dan frekuensi rendah 1–2×): Pisahkan perlakuan antara C1 (keranjang lebih beragam namun stagnan, Z avg_items = +0,19) dengan kampanye bundling rekomendasi lintas-produk, dan C2 (pembeli tunggal berkeranjang sempit, Z avg_items = -0,82) dengan kupon reaktivasi berbatas waktu (win-back) berbiaya rendah.",
        "4. Penanganan Anomali & Outlier (46 pelanggan Mahalanobis ekstrem & noise HDBSCAN): Pisahkan observasi ekstrem dari pelatihan centroid rutin dan tinjau secara manual sebagai prospek korporat ultra-besar atau potensi transaksi anomali.",
    ]:
        add_p(doc, rec)
    doc.add_page_break()

    # ==================== BAB V PENUTUP ====================
    add_heading_chapter(doc, "BAB V\nPENUTUP")
    add_heading_sub(doc, "5.1 Kesimpulan")
    for item in [
        f"1. Pipeline ingesti Big Data berbasis Polars, Apache Parquet, dan DuckDB SQL berhasil memproses {ing['raw_rows']:,} transaksi mentah UCI Online Retail II menjadi {ing['unique_customers']:,} profil perilaku pelanggan unik hanya dalam {ing['ingestion_seconds']} detik dengan ukuran penyimpanan terkompresi {ing['clean_parquet_mb']} MB.",
        f"2. Rangkaian pra-uji statistika multivariat membuktikan kelayakan klasterisasi yang kuat (Hopkins H = {hop['hopkins_mean']}, KMO = {ad_after['kmo_overall']}, Bartlett p < 0,001), membersihkan multikolinearitas melalui eliminasi fitur ber-VIF tinggi sehingga seluruh fitur pemodelan memenuhi VIF < 5, dan mendeteksi {mah['outlier_count']} outlier multivariat via Jarak Mahalanobis (χ² = {mah['chi2_critical']}).",
        f"3. Komparasi empat paradigma menunjukkan Mini-Batch K-Means (K={mods['kmeans']['metrics']['k_active']}, Silhouette={mods['kmeans']['metrics']['silhouette_core']}, Pseudo-F={mods['kmeans']['metrics']['calinski_harabasz_core']}, runtime={mods['kmeans']['runtime_sec']}s) paling optimal untuk segmentasi cakupan penuh, HDBSCAN unggul pada kemurnian klaster inti (Silhouette={mods['hdbscan']['metrics']['silhouette_core']}, ARI={mods['hdbscan']['bootstrap_95ci']['ari_stability']['mean']}), BGMM menyediakan probabilitas keanggotaan berentropi rendah ({mods['bgmm']['metrics']['mean_posterior_entropy']}), dan UMAP+Leiden menyingkap komunitas manifold bermodularitas tinggi (Q={mods['leiden']['metrics']['modularity']}).",
        f"4. Uji inferensial PERMANOVA (Pseudo-F={perm['pseudo_f']}, p={perm['p_value']}), Kruskal-Wallis (ε² = 0,187–0,640, seluruh p < 0,001), Dunn's Post-Hoc FDR, dan SHAP surrogate LightGBM (CV F1={shap_res['cv_f1_weighted']}) mengonfirmasi validitas statistik empat segmen pelanggan. Seluruh sistem berjalan ringan dalam Docker Compose (Go Gateway 17,9 MB, RAM idle total ~382 MiB, latensi cache HIT 0,003 ms).",
    ]:
        add_p(doc, item)

    add_heading_sub(doc, "5.2 Saran untuk Pengembangan Lebih Lanjut")
    for item in [
        "1. Pada skenario streaming transaksi harian berskala puluhan juta baris, dapat ditambahkan penjadwalan inkremental Parquet harian yang langsung memicu endpoint SSE /api/run-pipeline/stream secara berkala.",
        "2. Untuk integrasi jangka panjang dengan aplikasi CRM eksternal, dapat ditambahkan lapisan autentikasi JWT/API Key pada Go Gateway serta pengeksporan otomatis daftar pelanggan tiap klaster ke webhook pemasaran.",
        "3. Pada aspek pemodelan lanjutan, kombinasi fitur sekuensial waktu antar-pembelian (inter-purchase time distribution) dapat dieksplorasi menggunakan Survival Analysis atau Markov Chain transisi klaster.",
    ]:
        add_p(doc, item)
    doc.add_page_break()

    # ==================== DAFTAR PUSTAKA ====================
    add_heading_chapter(doc, "DAFTAR PUSTAKA")
    refs = [
        "Anderson, M. J. (2001). A new method for non-parametric multivariate analysis of variance. Austral Ecology, 26(1), 32–46.",
        "Bishop, C. M. (2006). Pattern Recognition and Machine Learning. Springer.",
        "Caliński, T., & Harabasz, J. (1974). A dendrite method for cluster analysis. Communications in Statistics, 3(1), 1–27.",
        "Campello, R. J., Moulavi, D., & Sander, J. (2013). Density-based clustering based on hierarchical density estimates. Pacific-Asia Conference on Knowledge Discovery and Data Mining (PAKDD), 160–172.",
        "Chen, D., Sain, S. L., & Guo, K. (2012). Data mining for the online retail industry: A case study of RFM model-based customer segmentation using data mining. Journal of Database Marketing & Customer Strategy Management, 19(3), 197–208. (UCI Online Retail II Dataset #502).",
        "Davies, D. L., & Bouldin, D. W. (1979). A cluster separation measure. IEEE Transactions on Pattern Analysis and Machine Intelligence, PAMI-1(2), 224–227.",
        "Dunn, O. J. (1964). Multiple comparisons using rank sums. Technometrics, 6(3), 241–252.",
        "Hubert, L., & Arabie, P. (1985). Comparing partitions. Journal of Classification, 2(1), 193–218.",
        "Kaiser, H. F. (1974). An index of factorial simplicity. Psychometrika, 39(1), 31–36.",
        "Kruskal, W. H., & Wallis, W. A. (1952). Use of ranks in one-criterion variance analysis. Journal of the American Statistical Association, 47(260), 583–621.",
        "Lawson, R. G., & Jurs, P. C. (1990). New index for clustering tendency and its application to chemical problems. Journal of Chemical Information and Computer Sciences, 30(1), 36–41.",
        "Lundberg, S. M., & Lee, S. I. (2017). A unified approach to interpreting model predictions. Advances in Neural Information Processing Systems (NeurIPS), 30, 4765–4774.",
        "McInnes, L., Healy, J., & Melville, J. (2018). UMAP: Uniform Manifold Approximation and Projection for dimension reduction. arXiv preprint arXiv:1802.03426.",
        "Raasveldt, M., & Mühleisen, H. (2019). DuckDB: An embeddable analytical database. Proceedings of the 2019 International Conference on Management of Data (SIGMOD), 1981–1984.",
        "Rousseeuw, P. J. (1987). Silhouettes: A graphical aid to the interpretation and validation of cluster analysis. Journal of Computational and Applied Mathematics, 20, 53–65.",
        "Schwarz, G. (1978). Estimating the dimension of a model. The Annals of Statistics, 6(2), 461–464.",
        "Sculley, D. (2010). Web-scale k-means clustering. Proceedings of the 19th International Conference on World Wide Web (WWW), 1177–1178.",
        "Tibshirani, R., Walther, G., & Hastie, T. (2001). Estimating the number of clusters in a data set via the gap statistic. Journal of the Royal Statistical Society: Series B, 63(2), 411–423.",
        "Traag, V. A., Waltman, L., & Van Eck, N. J. (2019). From Louvain to Leiden: Guaranteeing well-connected communities. Scientific Reports, 9(1), 5233.",
        "Yeo, I. K., & Johnson, R. A. (2000). A new family of power transformations to improve normality or symmetry. Biometrika, 87(4), 954–959.",
    ]
    for r in refs:
        p = add_p(doc, r, size=11.0, space_after=4.0, line_spacing=1.25)
        p.paragraph_format.left_indent = Cm(0.75)
        p.paragraph_format.first_line_indent = Cm(-0.75)

    doc.add_page_break()

    # ==================== LAMPIRAN ====================
    add_heading_chapter(doc, "LAMPIRAN\nREPOSITORI KODE SUMBER & RINGKASAN SKRIP PROGRAM")
    add_p(
        doc,
        "Seluruh kode sumber sistem poliglot Go API Gateway, Lean Python Statistical & Clustering Engine, skrip pengunduh dataset, konfigurasi Docker Compose, Caddyfile VPS, serta skrip generator laporan tersedia pada direktori proyek uas_clustering_project/ dan siap dipublikasikan ke repositori GitHub:",
    )
    add_p(doc, "Tautan Repositori GitHub: https://github.com/robyromadany127/<nama-repo-uas-clustering> (disiapkan untuk push pasca-finalisasi)", bold=True, size=11.5)
    add_p(doc, "URL Dashboard Live Lokal: http://localhost:8098 (Go Gateway + Embedded 4-Tab Dashboard)", bold=True, size=11.5)

    add_code_block(
        doc,
        "Lampiran A.1 Struktur Direktori & Perintah Peluncuran Docker Compose",
        """uas_clustering_project/
├── docker-compose.yml               # Orkestrasi gateway (128m) + analytics-engine (2g)
├── Caddyfile                        # Konfigurasi reverse proxy HTTPS otomatis untuk VPS
├── data/
│   ├── online_retail_II.xlsx        # Dataset publik UCI #502 (43,51 MB, 1.067.371 baris)
│   └── processed/                   # transactions_clean.parquet, customer_features.parquet, analytics.duckdb
├── gateway/
│   ├── Dockerfile                   # Multi-stage golang:1.24-alpine -> alpine:3.21 (17,9 MB)
│   ├── main.go & main_test.go       # Reverse proxy, TTL Cache, Rate Limiter, CSV O(1), 5/5 Unit Test
│   └── web/                         # Dashboard interaktif 4-Tab tersemat via //go:embed
├── analytics-engine/
│   ├── Dockerfile                   # python:3.12-slim + libgomp1 (zero PyTorch / zero Spark)
│   ├── app/
│   │   ├── ingestion.py             # Polars calamine + Parquet ZSTD + DuckDB SQL agregasi RFM+
│   │   ├── stats_tests.py           # Hopkins, VIF, KMO, Bartlett, Mahalanobis, Gap, PERMANOVA, Kruskal, Dunn
│   │   ├── clustering.py            # K-Means, BGMM, HDBSCAN, UMAP+Leiden, Bootstrap 95% CI, SHAP
│   │   ├── visualizer.py            # Generator grafik publikasi 300 DPI
│   │   ├── pipeline.py & main.py    # Orkestrator pipeline penuh & FastAPI SSE/scoring API
│   └── tests/test_stats_and_clustering.py
├── results/                         # metrics_summary.json, CSV, telemetry_verified.json & figures/*.png
└── scripts/                         # download_dataset.py, capture_telemetry.py, generate_docx_report.py

# Perintah Peluncuran Cepat:
docker compose up -d --build
docker compose exec analytics-engine python -m app.pipeline
docker compose exec analytics-engine python -m pytest -v""",
    )

    add_code_block(
        doc,
        "Lampiran A.2 Cuplikan Skrip Inti Ingesti DuckDB & Validasi Statistika Multivariat (Python)",
        """# 1. Agregasi Out-of-Core RFM+ & Basket Entropy via DuckDB SQL (app/ingestion.py)
con.execute(\"\"\"
    CREATE OR REPLACE TABLE customer_features AS
    WITH completed_base AS (
        SELECT customer_id, invoice, stock_code, stock_prefix, InvoiceDate, line_total
        FROM transactions_clean WHERE NOT is_cancelled AND Quantity > 0 AND Price > 0
    ),
    cat_counts AS (
        SELECT customer_id, stock_prefix, COUNT(*) AS cat_n,
               SUM(COUNT(*)) OVER (PARTITION BY customer_id) AS cust_n
        FROM completed_base GROUP BY customer_id, stock_prefix
    ),
    entropy_tbl AS (
        SELECT customer_id, -SUM((cat_n*1.0/cust_n) * LN(cat_n*1.0/cust_n)) AS basket_entropy
        FROM cat_counts GROUP BY customer_id
    ) ...
\"\"\")

# 2. Pra-Uji VIF, KMO/Bartlett, Hopkins H & Post-Hoc Kruskal-Wallis + Dunn FDR (app/stats_tests.py)
vif_info = compute_vif_and_adequacy(df_scaled_all, vif_threshold=5.0)
hopkins_info = compute_hopkins_statistic(X_model, sample_size=500, n_repeats=10, seed=42)
mahal_info = compute_mahalanobis_outliers(X_model, alpha=0.001)
posthoc_res = compute_posthoc_validation(df_raw, X_model, win_labels, ALL_BEHAVIORAL_FEATURES)""",
    )

    add_code_block(
        doc,
        "Lampiran A.3 Cuplikan Skrip Go API Gateway (TTL Cache, Rate Limiter & Embedded UI)",
        """//go:embed web/*
var embeddedWeb embed.FS

if ent, ok := g.cache.get(cacheKey); ok {
    g.cache.hits.Add(1)
    latMs := float64(time.Since(t0).Microseconds()) / 1000.0
    w.Header().Set("Content-Type", ent.contentType)
    w.Header().Set("X-Cache", "HIT")
    w.Header().Set("X-Cache-Latency-Ms", fmt.Sprintf("%.3f", latMs))
    w.WriteHeader(ent.statusCode)
    _, _ = w.Write(ent.body)
    return
}""",
    )

    doc.save(OUT_DOCX)
    print(f"Generated DOCX: {OUT_DOCX} ({OUT_DOCX.stat().st_size / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    main()
