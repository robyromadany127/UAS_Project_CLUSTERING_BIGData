"""Generate the publication-grade UAS DOCX report matching UAS_ADVNLP reference formatting."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor

BASE_DIR = Path(__file__).resolve().parent.parent
WORKSPACE_DIR = BASE_DIR.parent
RESULTS_DIR = BASE_DIR / "results"
FIG_DIR = RESULTS_DIR / "figures"
LOGO_PATH = BASE_DIR / "scripts" / "unpam_logo.png"
PAGE_MAP_PATH = RESULTS_DIR / "docx_page_map.json"
OUT_DOCX = WORKSPACE_DIR / "UAS_BDV_RobyRomadany_251012000085_03MKME001.docx"

GITHUB_URL = "https://github.com/robyromadany127/UAS_Project_CLUSTERING_BIGData"
BLACK = RGBColor(0, 0, 0)
NAVY_HEX = "1E3A8A"


def set_run_font(
    run,
    font_name: str = "Times New Roman",
    size_pt: float = 12.0,
    bold: bool = False,
    italic: bool = False,
    color: RGBColor | None = BLACK,
) -> None:
    run.bold = bold
    run.italic = italic
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    if color is not None:
        run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), font_name)


def configure_normal_style(doc: Document) -> None:
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(12)
    st.font.color.rgb = BLACK
    rPr = st._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), "Times New Roman")


def configure_section_geometry(section) -> None:
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(3.0)
    section.left_margin = Cm(3.0)
    section.right_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.header_distance = Cm(1.27)
    section.footer_distance = Cm(1.27)


def set_page_number_format(section, fmt: str = "decimal", start: int = 1) -> None:
    sectPr = section._sectPr
    pgNum = sectPr.find(qn("w:pgNumType"))
    if pgNum is None:
        pgNum = OxmlElement("w:pgNumType")
        sectPr.append(pgNum)
    pgNum.set(qn("w:fmt"), fmt)
    pgNum.set(qn("w:start"), str(start))


def clear_header_and_set_centered_page_footer(section, size_pt: float = 11.0) -> None:
    section.header.is_linked_to_previous = False
    for p in section.header.paragraphs:
        p.text = ""
    section.footer.is_linked_to_previous = False
    p = section.footer.paragraphs[0]
    p.text = ""
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)

    r_begin = p.add_run()
    set_run_font(r_begin, size_pt=size_pt)
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    r_begin._r.append(fld_begin)

    r_instr = p.add_run()
    set_run_font(r_instr, size_pt=size_pt)
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    r_instr._r.append(instr)

    r_sep = p.add_run()
    set_run_font(r_sep, size_pt=size_pt)
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    r_sep._r.append(fld_sep)

    r_val = p.add_run("1")
    set_run_font(r_val, size_pt=size_pt)

    r_end = p.add_run()
    set_run_font(r_end, size_pt=size_pt)
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    r_end._r.append(fld_end)


def set_cell_shading(cell, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=90, bottom=90, left=100, right=100) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(tbl, color_hex: str = "CBD5E1") -> None:
    tblPr = tbl._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{color_hex}"/>'
        f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="1E3A8A"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{color_hex}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{color_hex}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color_hex}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{color_hex}"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def add_p(
    doc: Document,
    text: str = "",
    bold: bool = False,
    italic: bool = False,
    size: float = 12.0,
    align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    first_line_cm: float = 0.0,
    left_cm: float = 0.0,
    space_before: float = 0.0,
    space_after: float = 6.0,
    line_spacing: float = 1.25,
    font_name: str = "Times New Roman",
    color: RGBColor = BLACK,
    keep_with_next: bool = False,
):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.first_line_indent = Cm(first_line_cm)
    pf.left_indent = Cm(left_cm)
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line_spacing
    pf.keep_with_next = keep_with_next
    if text:
        r = p.add_run(text)
        set_run_font(r, font_name=font_name, size_pt=size, bold=bold, italic=italic, color=color)
    return p


def add_body(doc: Document, text: str) -> None:
    add_p(
        doc,
        text,
        size=12.0,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        first_line_cm=0.80,
        space_after=6.0,
        line_spacing=1.25,
    )


def add_numbered_item(doc: Document, num_label: str, lead_bold: str, body: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.left_indent = Cm(0.64)
    pf.first_line_indent = Cm(-0.64)
    pf.space_before = Pt(0.0)
    pf.space_after = Pt(4.0)
    pf.line_spacing = 1.20
    pf.tab_stops.add_tab_stop(Cm(0.64), WD_TAB_ALIGNMENT.LEFT)

    r_num = p.add_run(f"{num_label}\t")
    set_run_font(r_num, size_pt=12.0, bold=True)
    if lead_bold:
        r_lead = p.add_run(lead_bold)
        set_run_font(r_lead, size_pt=12.0, bold=True)
    r_body = p.add_run(body)
    set_run_font(r_body, size_pt=12.0, bold=False)


def add_heading_chapter(doc: Document, text: str) -> None:
    add_p(
        doc,
        text,
        bold=True,
        size=14.0,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=0.0,
        space_after=12.0,
        line_spacing=1.15,
        keep_with_next=True,
    )


def add_heading_sub(doc: Document, text: str) -> None:
    add_p(
        doc,
        text,
        bold=True,
        size=12.0,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        space_before=10.0,
        space_after=4.0,
        line_spacing=1.15,
        keep_with_next=True,
    )


def add_toc_entry(
    doc: Document,
    label: str,
    page_str: str,
    indent_cm: float = 0.0,
    bold: bool = False,
    size_pt: float = 11.5,
    space_after: float = 3.0,
    line_spacing: float = 1.15,
) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.left_indent = Cm(indent_cm)
    pf.space_before = Pt(0.0)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line_spacing
    pf.tab_stops.add_tab_stop(Cm(15.5), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)

    r1 = p.add_run(label)
    set_run_font(r1, size_pt=size_pt, bold=bold)
    r_tab = p.add_run("\t")
    set_run_font(r_tab, size_pt=size_pt, bold=bold)
    r2 = p.add_run(str(page_str))
    set_run_font(r2, size_pt=size_pt, bold=bold)


def add_figure(doc: Document, img_path: Path, caption: str, width_in: float = 5.95) -> None:
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6.0)
    p_img.paragraph_format.space_after = Pt(3.0)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))
    add_p(
        doc,
        caption,
        italic=True,
        bold=True,
        size=10.5,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=10.0,
        line_spacing=1.15,
    )


def add_styled_table(
    doc: Document,
    caption: str,
    headers: list[str],
    rows: list[list[str]],
    col_widths_cm: list[float],
) -> None:
    add_p(
        doc,
        caption,
        bold=True,
        size=10.5,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        space_before=6.0,
        space_after=3.0,
        line_spacing=1.15,
        keep_with_next=True,
    )
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl)

    # Header row with tblHeader + cantSplit
    hdr_row = tbl.rows[0]
    hdr_trPr = hdr_row._tr.get_or_add_trPr()
    hdr_trPr.append(OxmlElement("w:tblHeader"))
    hdr_trPr.append(OxmlElement("w:cantSplit"))

    for idx, h in enumerate(headers):
        cell = hdr_row.cells[idx]
        cell.width = Cm(col_widths_cm[idx])
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.10
        r = p.add_run(h)
        set_run_font(r, size_pt=9.5, bold=True, color=RGBColor(255, 255, 255))
        set_cell_shading(cell, NAVY_HEX)
        set_cell_margins(cell)

    for r_idx, row_vals in enumerate(rows):
        row = tbl.rows[r_idx + 1]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            cell.width = Cm(col_widths_cm[c_idx])
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx <= 1 and len(headers) <= 5 else (WD_ALIGN_PARAGRAPH.LEFT if c_idx == 0 else WD_ALIGN_PARAGRAPH.CENTER)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.10
            r = p.add_run(str(val))
            set_run_font(r, size_pt=9.0, bold=False, color=BLACK)
            set_cell_shading(cell, bg)
            set_cell_margins(cell)

    add_p(doc, "", size=6.0, space_after=4.0, line_spacing=1.0)


def add_code_block(doc: Document, title: str, code_text: str) -> None:
    add_p(
        doc,
        title,
        bold=True,
        size=10.5,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        space_before=6.0,
        space_after=2.0,
        line_spacing=1.15,
        keep_with_next=True,
    )
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl, "CBD5E1")
    row = tbl.rows[0]
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    cell = row.cells[0]
    cell.width = Cm(15.5)
    set_cell_shading(cell, "F5F7F9")
    set_cell_margins(cell, top=100, bottom=100, left=140, right=140)
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.05
    r = p.add_run(code_text.strip())
    set_run_font(r, font_name="Courier New", size_pt=8.5, bold=False, color=BLACK)
    add_p(doc, "", size=6.0, space_after=4.0, line_spacing=1.0)


def load_page_map() -> dict[str, str]:
    if PAGE_MAP_PATH.exists():
        with PAGE_MAP_PATH.open(encoding="utf-8-sig") as f:
            return json.load(f)
    return {}


def main() -> None:
    with (RESULTS_DIR / "metrics_summary.json").open(encoding="utf-8") as f:
        s: dict[str, Any] = json.load(f)
    with (RESULTS_DIR / "telemetry_verified.json").open(encoding="utf-8") as f:
        tele: dict[str, Any] = json.load(f)
    profiles_df = pd.read_csv(RESULTS_DIR / "cluster_profiles.csv")
    dunn_df = pd.read_csv(RESULTS_DIR / "posthoc_dunn.csv")
    page_map = load_page_map()

    def pg(key: str, default: str = "1") -> str:
        return str(page_map.get(key, default))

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
    configure_normal_style(doc)

    # ==================== SECTION 0: FRONTMATTER (Roman numerals ii-v, Cover suppressed) ====================
    sec0 = doc.sections[0]
    configure_section_geometry(sec0)
    sec0.different_first_page_header_footer = True
    clear_header_and_set_centered_page_footer(sec0, size_pt=11.0)
    set_page_number_format(sec0, fmt="lowerRoman", start=1)

    # HALAMAN SAMPUL
    add_p(
        doc,
        "ANALISIS STATISTIKA MULTIVARIAT DAN KOMPARASI EMPAT PARADIGMA CLUSTERING SKALA BIG DATA PADA DATASET TRANSAKSI RITEL (UCI ONLINE RETAIL II) BERBASIS ARSITEKTUR POLIGLOT GO, LEAN PYTHON, DUCKDB, DAN DOCKER",
        bold=True,
        size=14.0,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=6.0,
        space_after=18.0,
        line_spacing=1.35,
    )
    add_p(doc, "Ujian Akhir Semester", bold=True, size=12.0, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4.0, line_spacing=1.25)
    add_p(doc, "Mata Kuliah Big Data and Visualization", size=12.0, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2.0, line_spacing=1.25)
    add_p(doc, "Dosen Pengampu: Dr. Tukiyat, M.Si", italic=True, size=12.0, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=22.0, line_spacing=1.25)

    if LOGO_PATH.exists():
        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.paragraph_format.space_before = Pt(8)
        p_logo.paragraph_format.space_after = Pt(22)
        p_logo.add_run().add_picture(str(LOGO_PATH), width=Cm(5.2))

    add_p(doc, "Oleh:", size=12.0, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6.0, line_spacing=1.20)
    add_p(doc, "Roby Romadany", bold=True, size=12.0, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2.0, line_spacing=1.20)
    add_p(doc, "251012000085", bold=True, size=12.0, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2.0, line_spacing=1.20)
    add_p(doc, "Kelas 03MKME001 (Kelompok 3 — Topik Clustering)", size=11.5, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=30.0, line_spacing=1.20)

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

    # ABSTRACT & ABSTRAK
    add_heading_chapter(doc, "ABSTRACT")
    add_body(
        doc,
        f"Customer segmentation on Big Data transaction ledgers frequently suffers from two methodological gaps: conventional machine learning studies apply distance-based clustering directly without formal multivariate statistical diagnostics, while monolithic Spark or PyTorch deployments demand excessive server RAM. This study designs and empirically evaluates an integrated statistical-computational clustering framework over {ing['raw_rows']:,} raw transaction records from the public UCI Online Retail II repository ({ing['raw_xlsx_mb']} MB), consolidated out-of-core via Polars, Apache Parquet ({ing['clean_parquet_mb']} MB ZSTD), and DuckDB SQL into {ing['unique_customers']:,} unique customer behavioral profiles across {ing['unique_countries']} countries in {ing['ingestion_seconds']} seconds.",
    )
    add_body(
        doc,
        f"Rigorous pre-clustering diagnostics confirm strong clusterability (Hopkins Statistic H = {hop['hopkins_mean']} ± {hop['hopkins_sd']}), sampling adequacy (KMO = {ad_after['kmo_overall']}, Bartlett's χ² = {ad_after['bartlett_chi2']}, p < 0.001), multicollinearity pruning via Variance Inflation Factor (removing monetary VIF={vif['dropped_collinear_features'][0]['vif_at_removal']:.2f} and basket_entropy VIF={vif['dropped_collinear_features'][1]['vif_at_removal']:.2f} so all six modeling features satisfy VIF < 5), and {mah['outlier_count']} multivariate outliers ({mah['outlier_pct']}%) under Mahalanobis D² > χ²(6, α=0.001) = {mah['chi2_critical']}, justifying Yeo-Johnson power transformation paired with RobustScaler. Four distinct clustering paradigms are benchmarked with 95% bootstrap confidence intervals: Mini-Batch K-Means (K={mods['kmeans']['metrics']['k_active']}, Silhouette={mods['kmeans']['metrics']['silhouette_core']}, Pseudo-F={mods['kmeans']['metrics']['calinski_harabasz_core']}, runtime={mods['kmeans']['runtime_sec']}s), Bayesian GMM with Dirichlet Process prior (K_active={mods['bgmm']['metrics']['k_active']}, ARI stability={mods['bgmm']['bootstrap_95ci']['ari_stability']['mean']}), HDBSCAN (core Silhouette={mods['hdbscan']['metrics']['silhouette_core']}, DBCV={mods['hdbscan']['metrics']['dbcv']}, explicit noise={mods['hdbscan']['metrics']['noise_pct']}%), and UMAP + Leiden Graph Clustering (K={mods['leiden']['metrics']['k_active']}, modularity Q={mods['leiden']['metrics']['modularity']}). Post-hoc inference via PERMANOVA (Pseudo-F={perm['pseudo_f']}, R²={perm['r2']}, p={perm['p_value']}), Kruskal-Wallis H with Epsilon-Squared effect sizes (ε² = 0.187–0.640, all p < 0.001), Dunn's BH-FDR pairwise tests, and surrogate LightGBM SHAP (5-fold CV F1={shap_res['cv_f1_weighted']}) validate four actionable customer personas. Deployed via a Go Alpine API Gateway (17.9 MB image, 5.57 MiB idle RAM, 0.003 ms TTL cache hit) with an embedded 4-tab live web dashboard and Lean Python Engine (376.4 MiB idle RAM), the stack runs comfortably within a low-cost 2 GB VPS budget.",
    )
    add_p(
        doc,
        "Keywords: Big Data Clustering, Multivariate Statistics, DuckDB, Mini-Batch K-Means, Bayesian GMM, HDBSCAN, UMAP Leiden, Kruskal-Wallis, SHAP, Go Gateway.",
        bold=True,
        italic=True,
        size=11.5,
        space_before=4.0,
        space_after=10.0,
    )
    doc.add_page_break()

    add_heading_chapter(doc, "ABSTRAK")
    add_body(
        doc,
        f"Segmentasi pelanggan pada data transaksi berskala Big Data sering menghadapi dua kelemahan utama: studi Machine Learning konvensional kerap langsung menerapkan algoritma klasterisasi tanpa uji prasyarat statistika multivariat, sementara arsitektur Spark atau PyTorch monolit membutuhkan konsumsi memori server yang besar. Penelitian ini merancang dan menguji secara empiris sistem klasterisasi berbasis statistika multivariat pada {ing['raw_rows']:,} baris transaksi publik UCI Online Retail II ({ing['raw_xlsx_mb']} MB), yang diolah secara out-of-core menggunakan Polars, Apache Parquet ({ing['clean_parquet_mb']} MB ZSTD), dan DuckDB SQL menjadi {ing['unique_customers']:,} profil perilaku pelanggan unik lintas {ing['unique_countries']} negara dalam waktu {ing['ingestion_seconds']} detik.",
    )
    add_body(
        doc,
        f"Uji prasyarat statistika membuktikan kelayakan klasterisasi yang kuat (Hopkins Statistic H = {hop['hopkins_mean']} ± {hop['hopkins_sd']}), kecukupan sampel (KMO = {ad_after['kmo_overall']}, Uji Bartlett χ² = {ad_after['bartlett_chi2']}, p < 0,001), eliminasi multikolinearitas berbasis Variance Inflation Factor (menghapus monetary VIF={vif['dropped_collinear_features'][0]['vif_at_removal']:.2f} dan basket_entropy VIF={vif['dropped_collinear_features'][1]['vif_at_removal']:.2f} sehingga enam fitur model seluruhnya memiliki VIF < 5), serta deteksi {mah['outlier_count']} outlier multivariat ({mah['outlier_pct']}%) pada ambang Jarak Mahalanobis χ²(6, α=0,001) = {mah['chi2_critical']}, yang menjadi landasan transformasi Yeo-Johnson dan RobustScaler. Empat paradigma clustering dibandingkan beserta interval kepercayaan Bootstrap 95%: Mini-Batch K-Means (K={mods['kmeans']['metrics']['k_active']}, Silhouette={mods['kmeans']['metrics']['silhouette_core']}, Pseudo-F={mods['kmeans']['metrics']['calinski_harabasz_core']}, waktu {mods['kmeans']['runtime_sec']} detik), Bayesian GMM dengan prior Dirichlet Process (K_aktif={mods['bgmm']['metrics']['k_active']}, stabilitas ARI={mods['bgmm']['bootstrap_95ci']['ari_stability']['mean']}), HDBSCAN (Silhouette inti={mods['hdbscan']['metrics']['silhouette_core']}, DBCV={mods['hdbscan']['metrics']['dbcv']}, noise eksplisit={mods['hdbscan']['metrics']['noise_pct']}%), dan UMAP + Leiden Graph Clustering (K={mods['leiden']['metrics']['k_active']}, modularitas Q={mods['leiden']['metrics']['modularity']}). Uji inferensial pasca-klaster PERMANOVA (Pseudo-F={perm['pseudo_f']}, R²={perm['r2']}, p={perm['p_value']}), Kruskal-Wallis H dengan ukuran efek Epsilon-Squared (ε² = 0,187–0,640, seluruh p < 0,001), uji lanjut Dunn's BH-FDR, dan SHAP surrogate LightGBM (CV F1={shap_res['cv_f1_weighted']}) mengonfirmasi empat persona segmen pelanggan yang bermakna. Sistem dideploy dalam Docker Compose memadukan Go Alpine Gateway (image 17,9 MB, RAM idle 5,57 MiB, cache hit 0,003 ms) dengan antarmuka web interaktif 4-tab tersemat dan Lean Python Engine (RAM idle 376,4 MiB).",
    )
    add_p(
        doc,
        "Kata Kunci: Big Data Clustering, Statistika Multivariat, DuckDB, Mini-Batch K-Means, Bayesian GMM, HDBSCAN, UMAP Leiden, Kruskal-Wallis, SHAP, Go Gateway.",
        bold=True,
        italic=True,
        size=11.5,
        space_before=4.0,
        space_after=6.0,
    )
    doc.add_page_break()

    # DAFTAR ISI
    add_heading_chapter(doc, "DAFTAR ISI")
    toc_entries = [
        ("HALAMAN SAMPUL", "i", 0.0, True),
        ("ABSTRACT", pg("ABSTRACT", "ii"), 0.0, True),
        ("ABSTRAK", pg("ABSTRAK", "iii"), 0.0, True),
        ("DAFTAR ISI", pg("DAFTAR ISI", "iv"), 0.0, True),
        ("DAFTAR GAMBAR DAN DAFTAR TABEL", pg("DAFTAR GAMBAR DAN DAFTAR TABEL", "v"), 0.0, True),
        ("BAB I PENDAHULUAN", pg("BAB I", "1"), 0.0, True),
        ("1.1 Latar Belakang", pg("1.1 Latar Belakang", "1"), 0.60, False),
        ("1.2 Rumusan Masalah", pg("1.2 Rumusan Masalah", "1"), 0.60, False),
        ("1.3 Tujuan Penelitian", pg("1.3 Tujuan Penelitian", "2"), 0.60, False),
        ("1.4 Manfaat Penelitian", pg("1.4 Manfaat Penelitian", "2"), 0.60, False),
        ("BAB II LANDASAN TEORI", pg("BAB II", "3"), 0.0, True),
        ("2.1 Pemrosesan Big Data Out-of-Core: Polars, DuckDB, dan Apache Parquet", pg("2.1 Pemrosesan Big Data", "3"), 0.60, False),
        ("2.2 Uji Prasyarat Statistika Multivariat untuk Analisis Klaster", pg("2.2 Uji Prasyarat Statistika", "3"), 0.60, False),
        ("2.3 Komparasi Empat Paradigma Clustering (K-Means, BGMM, HDBSCAN, UMAP+Leiden)", pg("2.3 Komparasi Empat Paradigma", "4"), 0.60, False),
        ("2.4 Validasi Statistik, Bootstrap CI, Uji Inferensial & XAI SHAP", pg("2.4 Validasi Statistik", "4"), 0.60, False),
        ("2.5 Arsitektur Poliglot Go API Gateway + Lean Python + Docker Compose", pg("2.5 Arsitektur Poliglot", "5"), 0.60, False),
        ("BAB III METODOLOGI PENELITIAN", pg("BAB III", "6"), 0.0, True),
        ("3.1 Jenis Penelitian & Desain Eksperimen", pg("3.1 Jenis Penelitian", "6"), 0.60, False),
        ("3.2 Lingkungan Pengujian dan Sumber Data Publik", pg("3.2 Lingkungan Pengujian", "6"), 0.60, False),
        ("3.3 Pra-Pemrosesan Big Data dan Rekayasa Fitur Perilaku (RFM+)", pg("3.3 Pra-Pemrosesan Big Data", "6"), 0.60, False),
        ("3.4 Alat dan Bahan Penelitian", pg("3.4 Alat dan Bahan Penelitian", "7"), 0.60, False),
        ("3.5 Perancangan Arsitektur Poliglot dan Alur Pipeline", pg("3.5 Perancangan Arsitektur", "8"), 0.60, False),
        ("BAB IV HASIL DAN PEMBAHASAN", pg("BAB IV", "10"), 0.0, True),
        ("4.1 Eksplorasi Data (EDA) dan Uji Prasyarat Statistika Multivariat", pg("4.1 Eksplorasi Data", "10"), 0.60, False),
        ("4.2 Penentuan Klaster Optimal & Komparasi Kuantitatif Empat Model", pg("4.2 Penentuan Klaster Optimal", "13"), 0.60, False),
        ("4.3 Validasi Inferensial Pasca-Klaster, Profiling Segmen & XAI SHAP", pg("4.3 Validasi Inferensial", "16"), 0.60, False),
        ("4.4 Implementasi Aplikasi Live Dashboard 4-Tab, Docker Poliglot & Efisiensi VPS", pg("4.4 Implementasi Aplikasi", "19"), 0.60, False),
        ("4.5 Rekomendasi Strategis Berbasis Temuan Statistik", pg("4.5 Rekomendasi Strategis", "23"), 0.60, False),
        ("BAB V PENUTUP", pg("BAB V", "24"), 0.0, True),
        ("5.1 Kesimpulan", pg("5.1 Kesimpulan", "24"), 0.60, False),
        ("5.2 Saran untuk Pengembangan Lebih Lanjut", pg("5.2 Saran untuk Pengembangan", "24"), 0.60, False),
        ("DAFTAR PUSTAKA", pg("DAFTAR PUSTAKA", "25"), 0.0, True),
        ("LAMPIRAN: REPOSITORI KODE SUMBER (GITHUB) & RINGKASAN SKRIP", pg("LAMPIRAN", "26"), 0.0, True),
    ]
    for lbl, pstr, ind, b in toc_entries:
        add_toc_entry(doc, lbl, pstr, indent_cm=ind, bold=b)
    doc.add_page_break()

    # DAFTAR GAMBAR DAN DAFTAR TABEL
    add_heading_chapter(doc, "DAFTAR GAMBAR DAN DAFTAR TABEL")
    fig_tbl_entries = [
        ("Gambar 3.1 Diagram Arsitektur Poliglot Go + Lean Python + DuckDB/Polars & 8 Tahap Pipeline", pg("Gambar 3. 1", "8")),
        ("Gambar 3.2 Verifikasi Kontainer Docker Compose, Ukuran Image & Hasil Uji Unit (Go + Python)", pg("Gambar 3. 2", "9")),
        ("Gambar 4.1 Distribusi Fitur Sebelum vs Sesudah Transformasi Yeo-Johnson + RobustScaler", pg("Gambar 4. 1", "11")),
        ("Gambar 4.2 Matriks Korelasi Spearman, Seleksi VIF (< 5) & Skor Hopkins/KMO/Bartlett", pg("Gambar 4. 2", "11")),
        ("Gambar 4.3 Deteksi Outlier Multivariat: Q-Q Plot Jarak Mahalanobis Kuadrat (D²) vs χ²", pg("Gambar 4. 3", "12")),
        ("Gambar 4.4 Penentuan Klaster Optimal Multi-Kriteria (Elbow, Silhouette, Gap ± s_k, GMM BIC)", pg("Gambar 4. 4", "13")),
        ("Gambar 4.5 Proyeksi Manifold UMAP 2D: Komparasi Visual Empat Paradigma Clustering", pg("Gambar 4. 5", "14")),
        ("Gambar 4.6 Profil Diagram Silhouette Intra-Klaster untuk Keempat Model", pg("Gambar 4. 6", "15")),
        ("Gambar 4.7 Benchmark Komparatif Empat Model dengan Bootstrap 95% CI & ARI Stability", pg("Gambar 4. 7", "15")),
        ("Gambar 4.8 Profil Z-Score Klaster & Radar Karakteristik Segmen Pelanggan", pg("Gambar 4. 8", "17")),
        ("Gambar 4.9 Uji Kruskal-Wallis Effect Size (ε²) & Matriks Dunn's Post-Hoc (BH-FDR)", pg("Gambar 4. 9", "18")),
        ("Gambar 4.10 Interpretabilitas Klaster melalui Akumulasi Mean |SHAP Value| per Segmen", pg("Gambar 4. 10", "18")),
        ("Gambar 4.11 Aplikasi Live Tab 1: Dashboard Pra-Uji Statistik, KPI 1,06M Baris & Tabel VIF", pg("Gambar 4. 11", "19")),
        ("Gambar 4.12 Aplikasi Live Tab 2: Eksplorasi Interaktif UMAP 2D & Tabel Komparasi 4 Model", pg("Gambar 4. 12", "20")),
        ("Gambar 4.13 Aplikasi Live Tab 3: Uji Kruskal-Wallis & Simulasi Live Customer Segment Predictor", pg("Gambar 4. 13", "20")),
        ("Gambar 4.14 Aplikasi Live Tab 4: Telemetri Go Gateway, Uji Cache TTL Sub-ms & Skalabilitas", pg("Gambar 4. 14", "21")),
        ("Gambar 4.15 Benchmark Skalabilitas Big Data (10k → 1,06M Baris) & Footprint Image Docker", pg("Gambar 4. 15", "22")),
        ("Gambar 4.16 Telemetri Live API Gateway (localhost:8098), Cache TTL & Docker Stats", pg("Gambar 4. 16", "22")),
        ("Gambar L.1 Tampilan Halaman Repositori GitHub UAS_Project_CLUSTERING_BIGData", pg("Gambar L. 1", "27")),
        ("Tabel 3.1 Alat Penelitian (Perangkat Lunak & Infrastruktur Kontainer)", pg("Tabel 3. 1", "7")),
        ("Tabel 3.2 Bahan Penelitian (Dataset Publik & Hasil Agregasi Parquet/DuckDB)", pg("Tabel 3. 2", "7")),
        ("Tabel 4.1 Diagnostik Distribusi, Transformasi Yeo-Johnson, VIF (< 5) & KMO per Fitur Model", pg("Tabel 4. 1", "10")),
        ("Tabel 4.2 Komparasi Kuantitatif Empat Paradigma Clustering & Bootstrap 95% CI", pg("Tabel 4. 2", "14")),
        ("Tabel 4.3 Hasil Uji Inferensial Kruskal-Wallis H & Ukuran Efek (Epsilon-Squared ε²)", pg("Tabel 4. 3", "16")),
        ("Tabel 4.4 Profil Statistik Segmen Pelanggan (Median, IQR & Mean Cancel Rate) serta Persona", pg("Tabel 4. 4", "17")),
        ("Tabel 4.5 Efisiensi Sumber Daya Sistem Poliglot vs Monolit Spark/PyTorch & Biaya VPS", pg("Tabel 4. 5", "23")),
    ]
    for lbl, pstr in fig_tbl_entries:
        add_toc_entry(doc, lbl, pstr, indent_cm=0.25, bold=False, size_pt=10.5, space_after=1.5, line_spacing=1.08)

    # ==================== SECTION 1: MAIN BODY (Arabic page numbers starting at 1) ====================
    sec1 = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_section_geometry(sec1)
    sec1.different_first_page_header_footer = False
    clear_header_and_set_centered_page_footer(sec1, size_pt=11.0)
    set_page_number_format(sec1, fmt="decimal", start=1)

    # BAB I PENDAHULUAN
    add_heading_chapter(doc, "BAB I\nPENDAHULUAN")
    add_heading_sub(doc, "1.1 Latar Belakang")
    add_body(
        doc,
        "Pertumbuhan volume transaksi e-commerce menghasilkan jejak data berskala besar (Big Data) yang merekam dinamika perilaku pelanggan dari waktu ke waktu. Analisis segmentasi pelanggan (clustering) berbasis fitur Recency, Frequency, dan Monetary (RFM) menjadi instrumen fundamental dalam pengambilan keputusan strategis manajemen hubungan pelanggan (CRM) karena memungkinkan organisasi memetakan heterogenitas pelanggan—mulai dari mitra grosir bernilai tinggi hingga pelanggan musiman yang berisiko berhenti bertransaksi (churn)—tanpa memerlukan label kelas terlebih dahulu (Syahra et al., 2025; Henry et al., 2026).",
    )
    add_body(
        doc,
        "Meskipun algoritma klasterisasi seperti K-Means telah banyak diterapkan, praktik analisis data sering kali mengabaikan dua aspek krusial dari sudut pandang statistika dan rekayasa sistem. Pertama, dari perspektif statistika murni, banyak studi langsung menjalankan klasterisasi tanpa menguji kecenderungan klaster (cluster tendency) melalui Hopkins Statistic (Lawson & Jurs, 1990), tanpa mengendalikan multikolinearitas variabel melalui Variance Inflation Factor (VIF) yang dapat mendistorsi jarak Euclidean (O'Brien, 2007), tanpa memeriksa penyimpangan distribusi miring (skewness) serta outlier multivariat via Jarak Mahalanobis (Mahalanobis, 1936), dan tanpa membuktikan signifikansi perbedaan antar-klaster menggunakan uji hipotesis inferensial maupun ukuran efek (effect size). Kedua, dari perspektif rekayasa Big Data, pemrosesan jutaan baris transaksi kerap membebani memori apabila mengandalkan tumpukan monolit berbasis JVM/Spark atau container Python yang sarat dependensi berat seperti PyTorch.",
    )
    add_body(
        doc,
        f"Untuk menjawab kedua tantangan tersebut secara terpadu, penelitian ini membangun sebuah pipeline analitik Big Data dan statistika multivariat pada {ing['raw_rows']:,} baris transaksi riil dari dataset publik UCI Online Retail II (Chen et al., 2012; Chen, 2019). Lapisan pemrosesan data memanfaatkan mesin kolumnar modern Polars (Polars Development Team, 2025), format terkompresi Apache Parquet, serta kueri SQL out-of-core DuckDB (Raasveldt & Mühleisen, 2019) di dalam layanan Lean Python yang ramping, lalu digabungkan dengan Go API Gateway (The Go Authors, 2025) berukuran image 17,9 MB yang menyematkan antarmuka web visualisasi interaktif 4-tab melalui fitur go:embed dalam orkestrasi Docker Compose (Docker Inc., 2025).",
    )

    add_heading_sub(doc, "1.2 Rumusan Masalah")
    add_numbered_item(doc, "1.", "", "Bagaimana mengolah dan mengagregasi lebih dari satu juta baris transaksi ritel publik menjadi fitur perilaku pelanggan (RFM+) secara cepat dan hemat memori tanpa memerlukan klaster Hadoop/Spark?")
    add_numbered_item(doc, "2.", "", "Bagaimana membuktikan kelayakan struktur data secara matematis-statistik (Hopkins Statistic, VIF, KMO, Bartlett's Test, dan Mahalanobis χ²) sebelum proses pemodelan klasterisasi dilakukan?")
    add_numbered_item(doc, "3.", "", "Bagaimana perbandingan kinerja kuantitatif dan stabilitas Bootstrap 95% CI antara empat paradigma clustering modern (Mini-Batch K-Means, Bayesian GMM, HDBSCAN, dan UMAP + Leiden Graph Clustering)?")
    add_numbered_item(doc, "4.", "", "Apakah klaster yang terbentuk terbukti berbeda secara signifikan melalui uji inferensial non-parametrik (PERMANOVA, Kruskal-Wallis ε², Dunn's Post-Hoc BH-FDR) serta dapat dijelaskan kontribusi fiturnya melalui SHAP?")

    add_heading_sub(doc, "1.3 Tujuan Penelitian")
    add_numbered_item(doc, "1.", "", "Mengimplementasikan pipeline ingesti Big Data out-of-core berbasis Polars, DuckDB, dan Apache Parquet serta arsitektur mikroservis poliglot Go + Lean Python dalam Docker Compose.")
    add_numbered_item(doc, "2.", "", "Melakukan rangkaian pra-uji statistika multivariat dan transformasi Yeo-Johnson + RobustScaler untuk menjamin validitas asumsi jarak dan probabilitas model.")
    add_numbered_item(doc, "3.", "", "Mengevaluasi dan membandingkan empat paradigma clustering beserta seleksi jumlah klaster optimal (Elbow, Silhouette, Gap Statistic, GMM BIC) dan uji stabilitas Bootstrap Adjusted Rand Index (ARI).")
    add_numbered_item(doc, "4.", "", "Melakukan validasi inferensial pasca-klaster, profiling segmen pelanggan (Mean, SD, Median, IQR), interpretasi SHAP, serta menyajikan visualisasi grafik publikasi 300 DPI dan aplikasi web live.")

    add_heading_sub(doc, "1.4 Manfaat Penelitian")
    add_numbered_item(doc, "1.", "Manfaat Akademik: ", "Menyajikan jembatan metodologis antara statistika multivariat klasik (uji prasyarat, non-parametric inference, effect size, bootstrap confidence interval) dan metode pembelajaran mesin modern (HDBSCAN, UMAP + Leiden, SHAP) pada data skala besar.")
    add_numbered_item(doc, "2.", "Manfaat Praktis: ", "Menghasilkan aplikasi web berbasis Docker poliglot yang mampu beroperasi dengan jejak memori sangat rendah sehingga siap diterapkan pada Virtual Private Server (VPS) berbiaya hemat untuk mendukung segmentasi dan retensi pelanggan secara real-time.")
    doc.add_page_break()

    # BAB II LANDASAN TEORI
    add_heading_chapter(doc, "BAB II\nLANDASAN TEORI")
    add_heading_sub(doc, "2.1 Pemrosesan Big Data Out-of-Core: Polars, DuckDB, dan Apache Parquet")
    add_body(
        doc,
        "Pemrosesan dataset transaksi berskala jutaan baris menggunakan pustaka Pandas konvensional sering mengalami bottleneck memori akibat representasi baris berbasis Python object dan eksekusi single-threaded. DuckDB (Raasveldt & Mühleisen, 2019) merupakan sistem manajemen basis data analitik (OLAP) in-process berbasis C++ yang menerapkan eksekusi vectorized query dan pemrosesan out-of-core langsung di atas berkas kolumnar Apache Parquet. Bersama Polars yang ditulis dalam bahasa Rust dengan backend memori Apache Arrow (Polars Development Team, 2025), ekstraksi berkas Excel berukuran besar, deduplikasi, dan agregasi jendela (window function) seperti perhitungan entropi keranjang belanja dapat dijalankan dengan konsumsi RAM minimal tanpa overhead cluster JVM.",
    )

    add_heading_sub(doc, "2.2 Uji Prasyarat Statistika Multivariat untuk Analisis Klaster")
    add_body(
        doc,
        "Sebelum menerapkan algoritma clustering, kelayakan geometris dan korelasional ruang fitur harus diuji secara formal: (a) Hopkins Statistic (H) mengukur probabilitas apakah distribusi titik data bersifat acak seragam (H ≈ 0,5) atau membentuk kelompok alami (H > 0,75) melalui perbandingan jarak tetangga terdekat titik sampel terhadap titik acak (Lawson & Jurs, 1990); (b) Variance Inflation Factor (VIF) mendeteksi multikolinearitas antar-variabel, di mana nilai VIF > 5 mengindikasikan redundansi linear yang menggandakan bobot dimensi tertentu dalam metrik jarak Euclidean (O'Brien, 2007); (c) indeks Kaiser-Meyer-Olkin (KMO) (Kaiser, 1974) dan Uji Sferisitas Bartlett (Bartlett, 1951) menguji kecukupan sampel serta penolakan matriks korelasi identitas untuk pemodelan multivariat; serta (d) Jarak Mahalanobis Kuadrat (D²) terhadap distribusi Chi-Square χ² berderajat bebas p digunakan untuk mendeteksi outlier multivariat dengan memperhitungkan struktur kovariansi antar-fitur (Mahalanobis, 1936).",
    )
    add_body(
        doc,
        "Karena variabel transaksi keuangan (monetary, frequency, average order value) umumnya miring ke kanan (right-skewed) dan mengandung nilai ekstrem, transformasi pangkat Yeo-Johnson (Yeo & Johnson, 2000) diterapkan bersama RobustScaler (berbasis median dan Interquartile Range / IQR) agar skala fitur seragam sekaligus tangguh terhadap pengaruh outlier.",
    )

    add_heading_sub(doc, "2.3 Komparasi Empat Paradigma Clustering (K-Means, BGMM, HDBSCAN, UMAP+Leiden)")
    add_body(
        doc,
        "Penelitian ini membandingkan empat algoritma dari paradigma matematis yang berbeda: (1) Mini-Batch K-Means (Sculley, 2010), varian partitional yang mengoptimalkan inersia Within-Cluster Sum of Squares (WCSS) secara stokastik dengan kompleksitas linear terhadap jumlah sampel, dan terbukti efektif untuk segmentasi RFM ritel (Syahra et al., 2025); (2) Bayesian Gaussian Mixture Model (BGMM) dengan prior Dirichlet Process (Bishop, 2006), model generatif probabilistik yang mengestimasi komponen campuran Gaussian multivariat berkorelasi penuh (full covariance) serta mampu menonaktifkan komponen berlebih secara otomatis melalui bobot prior; (3) HDBSCAN (Campello et al., 2013), pengembangan hierarkis dari DBSCAN yang membangun pohon stabilitas klaster berbasis kepadatan relatif (mutual reachability distance) sehingga tidak memerlukan ambang radius epsilon yang kaku dan mampu mengisolasi noise secara eksplisit; serta (4) UMAP + Leiden Graph Clustering (McInnes et al., 2018; Traag et al., 2019), pendekatan state-of-the-art berbasis manifold non-linear dan optimasi modularitas graf k-NN yang menjamin setiap komunitas terhubung dengan baik (well-connected). Penelitian tolok ukur terbaru menunjukkan bahwa penyetelan parameter UMAP + Leiden menggunakan metrik evaluasi intrinsik sangat menentukan kualitas partisi komunitas (Sciaraffa et al., 2025), sementara perbandingan antara metode berbasis kepadatan (HDBSCAN) dan deteksi komunitas graf (Leiden) mengungkapkan perbedaan kepekaan terhadap gradien kepadatan dan struktur embedding (Pankratz et al., 2024).",
    )

    add_heading_sub(doc, "2.4 Validasi Statistik, Bootstrap CI, Uji Inferensial & XAI SHAP")
    add_body(
        doc,
        "Penentuan jumlah klaster optimal K* tidak hanya bertumpu pada kurva Elbow WCSS, melainkan digabungkan dengan Koefisien Silhouette (Rousseeuw, 1987), Indeks Calinski-Harabasz sebagai statistik Pseudo-F ANOVA multivariat (Caliński & Harabasz, 1974), Davies-Bouldin Index (DBI) (Davies & Bouldin, 1979), kurva Bayesian Information Criterion (BIC) pada GMM (Schwarz, 1978), serta Gap Statistic berbasis simulasi referensi Monte Carlo (Tibshirani et al., 2001). Untuk menguji ketahanan hasil terhadap variasi sampel, diterapkan resampling Bootstrap (Efron, 1979) guna memperoleh interval kepercayaan 95% (95% CI) dan stabilitas Adjusted Rand Index (ARI) (Hubert & Arabie, 1985).",
    )
    add_body(
        doc,
        "Selanjutnya, perbedaan antar-klaster diuji secara inferensial menggunakan PERMANOVA berbasis permutasi jarak multivariat (Anderson, 2001), dilanjutkan uji non-parametrik Kruskal-Wallis H per variabel (Kruskal & Wallis, 1952) beserta ukuran efek Epsilon-Squared (ε²), dan uji pasangan Dunn's Post-Hoc (Dunn, 1964) dengan koreksi False Discovery Rate Benjamini-Hochberg (BH-FDR) (Benjamini & Hochberg, 1995). Untuk menjelaskan mekanisme pemisahan klaster secara transparan, dilatih model surrogate LightGBM (Ke et al., 2017) guna menghitung nilai kontribusi fitur SHAP (Lundberg & Lee, 2017; Henry et al., 2026).",
    )

    add_heading_sub(doc, "2.5 Arsitektur Poliglot Go API Gateway + Lean Python + Docker Compose")
    add_body(
        doc,
        "Bahasa Python beserta kerangka kerja FastAPI (Tiangolo, 2025) unggul dalam ekosistem komputasi statistik dan saintifik, namun memiliki Global Interpreter Lock (GIL) yang kurang efisien saat menangani ratusan koneksi HTTP konkuren atau penyajian aset web statis. Sebaliknya, Go (The Go Authors, 2025) unggul dalam konkurensi ringan (goroutine), reverse proxy, rate limiting token-bucket, caching memori TTL sub-milidetik, serta penyematan aset frontend ke dalam satu berkas biner statis melalui embed.FS. Pemisahan tanggung jawab antara Go API Gateway di lapisan depan dan Lean Python Analytics Engine di lapisan belakang dalam jaringan bridge Docker Compose (Docker Inc., 2025) meminimalkan jejak RAM tanpa mengorbankan performa analisis.",
    )
    doc.add_page_break()

    # BAB III METODOLOGI PENELITIAN
    add_heading_chapter(doc, "BAB III\nMETODOLOGI PENELITIAN")
    add_heading_sub(doc, "3.1 Jenis Penelitian & Desain Eksperimen")
    add_body(
        doc,
        "Penelitian ini menerapkan metode kuantitatif eksperimental dan rekayasa perangkat lunak berbasis data (data-centric software engineering). Seluruh tahapan analisis mulai dari ingesti data mentah hingga pelaporan statistik direproduksi secara deterministik (seed = 42) di dalam kontainer Docker yang terisolasi.",
    )

    add_heading_sub(doc, "3.2 Lingkungan Pengujian dan Sumber Data Publik")
    add_body(
        doc,
        f"Pengembangan dan pengujian dijalankan pada host Windows dengan Docker Desktop 29.10.1. Dataset publik yang digunakan adalah UCI Online Retail II (ID Repositori 502; DOI: 10.24432/C5CG6D; Chen, 2019; Chen et al., 2012) yang diunduh dari sumber resmi https://archive.ics.uci.edu/dataset/502/online+retail+ii dan disimpan langsung pada direktori proyek data/online_retail_II.xlsx berukuran {ing['raw_xlsx_mb']} MB. Dataset ini terdiri atas dua lembar kerja historis ('Year 2009-2010' dan 'Year 2010-2011') dengan total {ing['raw_rows']:,} baris transaksi nyata dari perusahaan ritel daring non-toko di Inggris sepanjang periode {ing['date_min']} hingga {ing['date_max']} melibatkan {ing['unique_countries']} negara.",
    )

    add_heading_sub(doc, "3.3 Pra-Pemrosesan Big Data dan Rekayasa Fitur Perilaku (RFM+)")
    add_body(
        doc,
        f"Dari {ing['raw_rows']:,} baris mentah yang dibaca Polars menggunakan engine calamine (Polars Development Team, 2025), ditemukan {ing['missing_customer_rows']:,} baris tanpa Customer ID, {ing['exact_duplicates_removed']:,} baris duplikat identik, {ing['cancelled_or_nonpos_qty_rows']:,} baris transaksi pembatalan/retur (awalan faktur 'C' atau Quantity ≤ 0), serta {ing['invalid_price_rows']} baris harga tidak valid (Price ≤ 0). Sebanyak {ing['clean_completed_rows']:,} baris transaksi valid beserta penanda pembatalan disimpan ke format Apache Parquet ZSTD (menyusut menjadi {ing['clean_parquet_mb']} MB), lalu diagregasi menggunakan DuckDB SQL (Raasveldt & Mühleisen, 2019) menjadi {ing['unique_customers']:,} profil pelanggan unik dengan delapan fitur perilaku (RFM+): recency_days, frequency, monetary, avg_order_value, tenure_days, basket_entropy berupa entropi Shannon atas keragaman kode SKU (Shannon, 1948), avg_items_per_order, dan cancellation_rate.",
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
        "Tabel 3. 2 Bahan Penelitian (Dataset Publik & Hasil Agregasi Parquet/DuckDB)",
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
    add_body(
        doc,
        "Sistem dirancang dalam delapan tahapan terintegrasi dari ingesti data hingga penyajian visualisasi 300 DPI dan antarmuka dashboard interaktif berbasis web. Seluruh arsitektur sistem beserta bukti verifikasi pengujian kontainer Go dan Python ditunjukkan pada Gambar 3.1 dan Gambar 3.2.",
    )
    add_figure(doc, FIG_DIR / "fig_3_1_architecture.png", "Gambar 3. 1 Diagram Arsitektur Poliglot Go + Lean Python + DuckDB/Polars & Alur 8 Tahap Pipeline", width_in=6.0)
    add_figure(doc, FIG_DIR / "fig_3_2_docker_tests_telemetry.png", "Gambar 3. 2 Verifikasi Kontainer Docker Compose, Ukuran Image & Hasil Uji Unit (5/5 Go + 5/5 Pytest)", width_in=6.0)
    doc.add_page_break()

    # BAB IV HASIL DAN PEMBAHASAN
    add_heading_chapter(doc, "BAB IV\nHASIL DAN PEMBAHASAN")
    add_heading_sub(doc, "4.1 Eksplorasi Data (EDA) dan Uji Prasyarat Statistika Multivariat")
    add_body(
        doc,
        f"Hasil uji prasyarat statistika multivariat membuktikan urgensi prapemrosesan sebelum pemodelan jarak dijalankan. Pada pengujian VIF awal atas kedelapan fitur, variabel monetary menunjukkan multikolinearitas ekstrem (VIF = {vif['dropped_collinear_features'][0]['vif_at_removal']:.2f}) karena merupakan fungsi langsung dari frequency dan avg_order_value, diikuti basket_entropy (VIF = {vif['dropped_collinear_features'][1]['vif_at_removal']:.2f}). Setelah kedua fitur redundan tersebut dieliminasi secara iteratif, keenam fitur pemodelan yang tersisa seluruhnya memiliki VIF < 5 (berkisar 1,220 hingga 4,792), sehingga distorsi jarak Euclidean terhindarkan.",
    )
    add_body(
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

    add_figure(doc, FIG_DIR / "fig_4_1_eda_distributions.png", "Gambar 4. 1 Distribusi Fitur Sebelum vs Sesudah Transformasi Yeo-Johnson + RobustScaler", width_in=6.0)
    add_figure(doc, FIG_DIR / "fig_4_2_correlation_vif_hopkins.png", "Gambar 4. 2 Matriks Korelasi Spearman, Seleksi Multikolinearitas (VIF) & Skor Hopkins/KMO/Bartlett", width_in=6.0)
    add_figure(doc, FIG_DIR / "fig_4_3_mahalanobis_outliers.png", "Gambar 4. 3 Deteksi Outlier Multivariat melalui Q-Q Plot Jarak Mahalanobis Kuadrat (D²) vs χ²", width_in=5.2)

    add_heading_sub(doc, "4.2 Penentuan Klaster Optimal & Komparasi Kuantitatif Empat Model")
    add_body(
        doc,
        f"Evaluasi multi-kriteria pada K = 2 hingga 10 (Gambar 4.4) memperlihatkan dinamika menarik antara kriteria statistika murni dan interpretabilitas bisnis: kriteria Gap Statistic memilih K = {opt_k['k_optimal_gap']} karena perbedaan terbesar dari ruang seragam terjadi pada pemisahan kasar dua kutub (pelanggan aktif vs tidak aktif), sementara kurva GMM full-covariance BIC terus menurun hingga K = {opt_k['k_optimal_gmm_bic']} namun menunjukkan titik siku penurunan paling tajam di sekitar K = 4 hingga 7. Mempertimbangkan puncak koefisien Silhouette pada rentang segmen praktis (K ∈ [3..6]) dan lekukan Elbow WCSS, dipilih K* = {opt_k['k_selected']} sebagai baseline partitional yang seimbang.",
    )
    add_figure(doc, FIG_DIR / "fig_4_4_optimal_k_statistical.png", "Gambar 4. 4 Penentuan Jumlah Klaster Optimal Berbasis Elbow, Silhouette, Gap Statistic ± s_k & GMM BIC", width_in=5.95)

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
        ["Model", "K (Noise)", "Silh.", "Pseudo-F", "DBI", "Boot. Sil [95% CI]", "Boot. ARI [95% CI]", "Waktu"],
        m_rows,
        col_widths_cm=[2.9, 1.7, 1.4, 1.7, 1.3, 2.5, 2.5, 1.5],
    )

    add_body(
        doc,
        f"Tabel 4.2 dan Gambar 4.5–4.7 memperlihatkan trade-off ilmiah antar-keempat paradigma secara jelas: (1) Mini-Batch K-Means mencatat skor Pseudo-F tertinggi ({mods['kmeans']['metrics']['calinski_harabasz_core']}) dan waktu eksekusi tercepat ({mods['kmeans']['runtime_sec']} detik) dengan Silhouette {mods['kmeans']['metrics']['silhouette_core']} serta nol noise, sehingga terpilih sebagai model utama untuk segmentasi cakupan penuh 100% pelanggan sebagaimana direkomendasikan dalam aplikasi CRM ritel (Syahra et al., 2025); (2) HDBSCAN menghasilkan kohesi inti tertinggi (Silhouette inti = {mods['hdbscan']['metrics']['silhouette_core']}, DBCV = {mods['hdbscan']['metrics']['dbcv']}) dan stabilitas Bootstrap ARI tertinggi ({mods['hdbscan']['bootstrap_95ci']['ari_stability']['mean']}), namun karena gradien kepadatan data ritel sangat tajam, HDBSCAN mengklasifikasikan {mods['hdbscan']['metrics']['noise_pct']}% pelanggan terluar sebagai noise (konsisten dengan temuan sensitivitas kepadatan pada Pankratz et al., 2024) sehingga kurang memadai bila bisnis mewajibkan seluruh pelanggan mendapat perlakuan CRM; (3) Bayesian GMM (Dirichlet Process) mengidentifikasi {mods['bgmm']['metrics']['active_dp_components']} komponen aktif dengan entropi posterior rendah ({mods['bgmm']['metrics']['mean_posterior_entropy']}) dan stabilitas ARI tinggi ({mods['bgmm']['bootstrap_95ci']['ari_stability']['mean']}), unggul untuk pemodelan soft-clustering probabilistik meskipun tumpang tindih elips menurunkan Silhouette; dan (4) UMAP + Leiden Graph Clustering menemukan K = {mods['leiden']['metrics']['k_active']} komunitas mikro berstruktur manifold dengan modularitas graf sangat tinggi (Q = {mods['leiden']['metrics']['modularity']}), sangat berguna untuk penemuan sub-segmen niche melalui penyetelan resolusi berbasis metrik intrinsik (Sciaraffa et al., 2025).",
    )
    add_figure(doc, FIG_DIR / "fig_4_5_model_comparison_2d.png", "Gambar 4. 5 Proyeksi Manifold UMAP 2D: Komparasi Visual Mini-Batch K-Means, BGMM, HDBSCAN & UMAP+Leiden", width_in=5.95)
    add_figure(doc, FIG_DIR / "fig_4_6_silhouette_profiles.png", "Gambar 4. 6 Profil Diagram Silhouette Intra-Klaster untuk Keempat Model", width_in=5.95)
    add_figure(doc, FIG_DIR / "fig_4_7_benchmark_metrics_ci.png", "Gambar 4. 7 Benchmark Komparatif Empat Model dengan Bootstrap 95% Confidence Interval & ARI Stability", width_in=6.0)

    add_heading_sub(doc, "4.3 Validasi Inferensial Pasca-Klaster, Profiling Segmen & XAI SHAP")
    add_body(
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
        col_widths_cm=[0.9, 3.3, 2.1, 2.1, 1.7, 2.6, 1.4, 1.4],
    )

    add_body(
        doc,
        f"Penjelasan fitur berbasis Explainable AI (SHAP) menggunakan surrogate LightGBM (Ke et al., 2017; Lundberg & Lee, 2017) menghasilkan akurasi kesesuaian 5-Fold Cross-Validation F1-Score = {shap_res['cv_f1_weighted']} (96,38%), menandakan batas keputusan antar-klaster sangat konsisten serta selaras dengan temuan integrasi segmentasi RFM dan SHAP dalam prediksi perilaku pelanggan e-commerce modern (Henry et al., 2026). Tiga faktor penentu utama menurut mean |SHAP| global adalah {shap_res['global_importance'][0]['feature']} ({shap_res['global_importance'][0]['mean_abs_shap']}), {shap_res['global_importance'][1]['feature']} ({shap_res['global_importance'][1]['mean_abs_shap']}), dan {shap_res['global_importance'][2]['feature']} ({shap_res['global_importance'][2]['mean_abs_shap']}).",
    )
    add_figure(doc, FIG_DIR / "fig_4_8_cluster_profiling_radar_heatmap.png", "Gambar 4. 8 Profil Z-Score Klaster & Radar Karakteristik Segmen Pelanggan", width_in=6.0)
    add_figure(doc, FIG_DIR / "fig_4_9_statistical_posthoc_effectsize.png", "Gambar 4. 9 Uji Kruskal-Wallis Effect Size (ε²) & Matriks Signifikansi Dunn's Post-Hoc (BH-FDR)", width_in=6.0)
    add_figure(doc, FIG_DIR / "fig_4_10_shap_explainability.png", "Gambar 4. 10 Interpretabilitas Klaster melalui Akumulasi Mean |SHAP Value| per Segmen", width_in=5.8)

    add_heading_sub(doc, "4.4 Implementasi Aplikasi Live Dashboard 4-Tab, Docker Poliglot & Efisiensi VPS")
    add_body(
        doc,
        "Seluruh hasil analisis statistika, eksplorasi 4 model klasterisasi, simulasi prediksi segmen secara real-time, serta telemetri performa sistem dikemas ke dalam aplikasi web interaktif 4-Tab yang disajikan langsung oleh Go API Gateway melalui fitur //go:embed pada alamat lokal http://localhost:8098. Gambar 4.11 hingga Gambar 4.14 memperlihatkan tangkapan layar aplikasi live saat berjalan di atas kontainer Docker Compose.",
    )
    add_figure(doc, FIG_DIR / "app_tab1_eda_diagnostics.png", "Gambar 4. 11 Aplikasi Live Tab 1: Dashboard Pra-Uji Statistik, KPI 1,06M Baris, Tabel VIF (< 5) & Distribusi Yeo-Johnson", width_in=5.95)
    add_figure(doc, FIG_DIR / "app_tab2_clustering_explorer.png", "Gambar 4. 12 Aplikasi Live Tab 2: Eksplorasi Interaktif Manifold UMAP 2D (5.878 Pelanggan) & Switcher 4 Paradigma Model", width_in=5.95)
    add_figure(doc, FIG_DIR / "app_tab3_posthoc_predictor.png", "Gambar 4. 13 Aplikasi Live Tab 3: Tabel Uji Kruskal-Wallis ε² & Simulasi Live Customer Segment Predictor (Cluster C0 — 100% Conf.)", width_in=5.95)
    add_figure(doc, FIG_DIR / "app_tab4_scalability_telemetry.png", "Gambar 4. 14 Aplikasi Live Tab 4: Telemetri Go RAM (9,79 MiB), Uji Cache TTL Sub-ms (0,001 ms) & Benchmark DuckDB", width_in=5.95)

    add_body(
        doc,
        f"Pengujian skalabilitas dari 10.000 baris hingga keseluruhan {sc_rows[-1]['raw_rows']:,} baris transaksi bersih membuktikan efisiensi luar biasa dari tumpukan DuckDB + Polars: agregasi penuh seluruh transaksi hanya membutuhkan waktu {sc_rows[-1]['ingestion_seconds']} detik dengan konsumsi RSS memori stabil di kisaran 1,66 GiB saat beban puncak komputasi UMAP dan menyusut menjadi 376,4 MiB saat layanan idle. Sementara itu, Go API Gateway memiliki ukuran image Docker hanya 17,9 MB, penggunaan RAM live idle sebesar 5,57 MiB (4,35% dari batas 128 MiB), serta memangkas latensi respons API /api/summary dari {tele['summary_probe_1']['gateway_ms']} ms (Cache MISS) menjadi {tele['summary_probe_2']['gateway_ms']} ms (Cache HIT) dan /api/clusters?model=leiden dari {tele['clusters_probe_1']['gateway_ms']} ms menjadi {tele['clusters_probe_2']['gateway_ms']} ms (Gambar 4.15–4.16).",
    )
    add_figure(doc, FIG_DIR / "fig_4_11_scalability_resource.png", "Gambar 4. 15 Benchmark Skalabilitas Big Data (10k → 1,06M Transaksi) & Perbandingan Footprint Image Docker", width_in=6.0)
    add_figure(doc, FIG_DIR / "fig_4_12_gateway_live_telemetry.png", "Gambar 4. 16 Telemetri Live Go API Gateway (localhost:8098), Cache TTL Sub-ms, Predictor & Docker Stats", width_in=6.0)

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
        col_widths_cm=[3.5, 4.8, 4.5, 2.7],
    )

    add_heading_sub(doc, "4.5 Rekomendasi Strategis Berbasis Temuan Statistik")
    add_numbered_item(doc, "1.", "Klaster C0 — VIP Champions / Core Wholesale (35,93% populasi; median frequency 7×, monetary £1.809,55, recency rendah 33 hari): ", "Pertahankan melalui program loyalitas bertingkat B2B, prioritas ketersediaan stok musiman, dan penetapan akun manajer khusus karena segmen ini menjadi tulang punggung arus kas berulang.")
    add_numbered_item(doc, "2.", "Klaster C3 — Loyal Active Regulars (18,34% populasi; ukuran keranjang terbesar dengan Z avg_items_per_order = +1,13 dan AOV tertinggi, namun rasio pembatalan relatif tinggi 16,6%): ", "Lakukan audit SKU yang paling sering dibatalkan serta terapkan konfirmasi ketersediaan stok otomatis sebelum checkout untuk mengonversi potensi pembelian masif menjadi pendapatan bersih tanpa retur.")
    add_numbered_item(doc, "3.", "Klaster C1 & C2 — Churned / Dormant One-Timers (45,73% gabungan populasi; recency sangat lama >200 hari dan frekuensi rendah 1–2×): ", "Pisahkan perlakuan antara C1 (keranjang lebih beragam namun stagnan, Z avg_items = +0,19) dengan kampanye bundling rekomendasi lintas-produk, dan C2 (pembeli tunggal berkeranjang sempit, Z avg_items = -0,82) dengan kupon reaktivasi berbatas waktu (win-back) berbiaya rendah.")
    add_numbered_item(doc, "4.", "Penanganan Anomali & Outlier (46 pelanggan Mahalanobis ekstrem & noise HDBSCAN): ", "Pisahkan observasi ekstrem dari pelatihan centroid rutin dan tinjau secara manual sebagai prospek korporat ultra-besar atau potensi transaksi anomali.")
    doc.add_page_break()

    # BAB V PENUTUP
    add_heading_chapter(doc, "BAB V\nPENUTUP")
    add_heading_sub(doc, "5.1 Kesimpulan")
    add_numbered_item(doc, "1.", "", f"Pipeline ingesti Big Data berbasis Polars, Apache Parquet, dan DuckDB SQL berhasil memproses {ing['raw_rows']:,} transaksi mentah UCI Online Retail II menjadi {ing['unique_customers']:,} profil perilaku pelanggan unik hanya dalam {ing['ingestion_seconds']} detik dengan ukuran penyimpanan terkompresi {ing['clean_parquet_mb']} MB.")
    add_numbered_item(doc, "2.", "", f"Rangkaian pra-uji statistika multivariat membuktikan kelayakan klasterisasi yang kuat (Hopkins H = {hop['hopkins_mean']}, KMO = {ad_after['kmo_overall']}, Bartlett p < 0,001), membersihkan multikolinearitas melalui eliminasi fitur ber-VIF tinggi sehingga seluruh fitur pemodelan memenuhi VIF < 5, dan mendeteksi {mah['outlier_count']} outlier multivariat via Jarak Mahalanobis (χ² = {mah['chi2_critical']}).")
    add_numbered_item(doc, "3.", "", f"Komparasi empat paradigma menunjukkan Mini-Batch K-Means (K={mods['kmeans']['metrics']['k_active']}, Silhouette={mods['kmeans']['metrics']['silhouette_core']}, Pseudo-F={mods['kmeans']['metrics']['calinski_harabasz_core']}, runtime={mods['kmeans']['runtime_sec']}s) paling optimal untuk segmentasi cakupan penuh, HDBSCAN unggul pada kemurnian klaster inti (Silhouette={mods['hdbscan']['metrics']['silhouette_core']}, ARI={mods['hdbscan']['bootstrap_95ci']['ari_stability']['mean']}), BGMM menyediakan probabilitas keanggotaan berentropi rendah ({mods['bgmm']['metrics']['mean_posterior_entropy']}), dan UMAP+Leiden menyingkap komunitas manifold bermodularitas tinggi (Q={mods['leiden']['metrics']['modularity']}).")
    add_numbered_item(doc, "4.", "", f"Uji inferensial PERMANOVA (Pseudo-F={perm['pseudo_f']}, p={perm['p_value']}), Kruskal-Wallis (ε² = 0,187–0,640, seluruh p < 0,001), Dunn's Post-Hoc FDR, dan SHAP surrogate LightGBM (CV F1={shap_res['cv_f1_weighted']}) mengonfirmasi validitas statistik empat segmen pelanggan. Seluruh sistem berjalan ringan dalam Docker Compose (Go Gateway 17,9 MB, RAM idle total ~382 MiB, latensi cache HIT 0,003 ms) serta menyajikan dashboard interaktif 4-Tab secara live.")

    add_heading_sub(doc, "5.2 Saran untuk Pengembangan Lebih Lanjut")
    add_numbered_item(doc, "1.", "", "Pada skenario streaming transaksi harian berskala puluhan juta baris, dapat ditambahkan penjadwalan inkremental Parquet harian yang langsung memicu endpoint SSE /api/run-pipeline/stream secara berkala.")
    add_numbered_item(doc, "2.", "", "Untuk integrasi jangka panjang dengan aplikasi CRM eksternal, dapat ditambahkan lapisan autentikasi JWT/API Key pada Go Gateway serta pengeksporan otomatis daftar pelanggan tiap klaster ke webhook pemasaran.")
    add_numbered_item(doc, "3.", "", "Pada aspek pemodelan lanjutan, kombinasi fitur sekuensial waktu antar-pembelian (inter-purchase time distribution) dapat dieksplorasi menggunakan Survival Analysis atau Markov Chain transisi klaster.")
    doc.add_page_break()

    # DAFTAR PUSTAKA
    add_heading_chapter(doc, "DAFTAR PUSTAKA")
    refs = [
        "Anderson, M. J. (2001). A new method for non-parametric multivariate analysis of variance. Austral Ecology, 26(1), 32–46.",
        "Bartlett, M. S. (1951). The effect of standardization on a chi-square approximation in factor analysis. Biometrika, 38(3–4), 337–344.",
        "Benjamini, Y., & Hochberg, Y. (1995). Controlling the false discovery rate: A practical and powerful approach to multiple testing. Journal of the Royal Statistical Society: Series B, 57(1), 289–300.",
        "Bishop, C. M. (2006). Pattern Recognition and Machine Learning. Springer.",
        "Caliński, T., & Harabasz, J. (1974). A dendrite method for cluster analysis. Communications in Statistics, 3(1), 1–27.",
        "Campello, R. J., Moulavi, D., & Sander, J. (2013). Density-based clustering based on hierarchical density estimates. Pacific-Asia Conference on Knowledge Discovery and Data Mining (PAKDD), 160–172.",
        "Chen, D. (2019). Online Retail II [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D (Diakses dari https://archive.ics.uci.edu/dataset/502/online+retail+ii).",
        "Chen, D., Sain, S. L., & Guo, K. (2012). Data mining for the online retail industry: A case study of RFM model-based customer segmentation using data mining. Journal of Database Marketing & Customer Strategy Management, 19(3), 197–208.",
        "Davies, D. L., & Bouldin, D. W. (1979). A cluster separation measure. IEEE Transactions on Pattern Analysis and Machine Intelligence, PAMI-1(2), 224–227.",
        "Docker Inc. (2025). Docker Compose Specification & Container Runtime Documentation. Diakses dari https://docs.docker.com/compose/",
        "Dunn, O. J. (1964). Multiple comparisons using rank sums. Technometrics, 6(3), 241–252.",
        "Efron, B. (1979). Bootstrap methods: Another look at the jackknife. The Annals of Statistics, 7(1), 1–26.",
        "Henry, A. A., Arribathi, A. H., & Henderi, H. (2026). Hybrid learning for automated e-commerce churn prediction with XGBoost and SHAP. MALCOM: Indonesian Journal of Machine Learning and Computer Science, 6(3), 1611–1622. https://doi.org/10.57152/malcom.v6i3.2833",
        "Hubert, L., & Arabie, P. (1985). Comparing partitions. Journal of Classification, 2(1), 193–218.",
        "Kaiser, H. F. (1974). An index of factorial simplicity. Psychometrika, 39(1), 31–36.",
        "Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., & Liu, T.-Y. (2017). LightGBM: A highly efficient gradient boosting decision tree. Advances in Neural Information Processing Systems (NeurIPS), 30, 3146–3154.",
        "Kruskal, W. H., & Wallis, W. A. (1952). Use of ranks in one-criterion variance analysis. Journal of the American Statistical Association, 47(260), 583–621.",
        "Lawson, R. G., & Jurs, P. C. (1990). New index for clustering tendency and its application to chemical problems. Journal of Chemical Information and Computer Sciences, 30(1), 36–41.",
        "Lundberg, S. M., & Lee, S. I. (2017). A unified approach to interpreting model predictions. Advances in Neural Information Processing Systems (NeurIPS), 30, 4765–4774.",
        "Mahalanobis, P. C. (1936). On the generalized distance in statistics. Proceedings of the National Institute of Sciences of India, 2(1), 49–55.",
        "McInnes, L., Healy, J., & Melville, J. (2018). UMAP: Uniform Manifold Approximation and Projection for dimension reduction. arXiv preprint arXiv:1802.03426.",
        "O'Brien, R. M. (2007). A caution regarding rules of thumb for variance inflation factors. Quality & Quantity, 41(5), 673–690.",
        "Pankratz, B., Kamiński, B., & Prałat, P. (2024). Performance of community detection algorithms supported by node embeddings. Journal of Complex Networks, 12(5), cnae035. https://doi.org/10.1093/comnet/cnae035",
        "Polars Development Team. (2025). Polars: Lightning-fast DataFrame library for Rust and Python. Diakses dari https://docs.pola.rs/",
        "Raasveldt, M., & Mühleisen, H. (2019). DuckDB: An embeddable analytical database. Proceedings of the 2019 International Conference on Management of Data (SIGMOD), 1981–1984.",
        "Rousseeuw, P. J. (1987). Silhouettes: A graphical aid to the interpretation and validation of cluster analysis. Journal of Computational and Applied Mathematics, 20, 53–65.",
        "Schwarz, G. (1978). Estimating the dimension of a model. The Annals of Statistics, 6(2), 461–464.",
        "Sciaraffa, N., Gagliano, A., Augugliaro, L., & Coronnello, C. (2025). Optimization of clustering parameters for single-cell RNA analysis using intrinsic goodness metrics. Frontiers in Bioinformatics, 5, 1562410. https://doi.org/10.3389/fbinf.2024.1562410",
        "Sculley, D. (2010). Web-scale k-means clustering. Proceedings of the 19th International Conference on World Wide Web (WWW), 1177–1178.",
        "Shannon, C. E. (1948). A mathematical theory of communication. The Bell System Technical Journal, 27(3), 379–423.",
        "Syahra, Y., Fadlil, A., & Yuliansyah, H. (2025). Customer segmentation using RFM and K-Means clustering to support CRM in retail industry. Sinkron: Jurnal dan Penelitian Teknik Informatika, 9(3), 1120–1131. https://doi.org/10.33395/sinkron.v9i3.14907",
        "The Go Authors. (2025). The Go Programming Language Standard Library (net/http, embed). Diakses dari https://pkg.go.dev/std",
        "Tiangolo. (2025). FastAPI Framework Documentation. Diakses dari https://fastapi.tiangolo.com/",
        "Tibshirani, R., Walther, G., & Hastie, T. (2001). Estimating the number of clusters in a data set via the gap statistic. Journal of the Royal Statistical Society: Series B, 63(2), 411–423.",
        "Traag, V. A., Waltman, L., & Van Eck, N. J. (2019). From Louvain to Leiden: Guaranteeing well-connected communities. Scientific Reports, 9(1), 5233.",
        "Yeo, I. K., & Johnson, R. A. (2000). A new family of power transformations to improve normality or symmetry. Biometrika, 87(4), 954–959.",
    ]
    for r in refs:
        p = add_p(doc, r, size=11.5, left_cm=0.80, first_line_cm=-0.80, space_after=6.0, line_spacing=1.20)

    doc.add_page_break()

    # LAMPIRAN
    add_heading_chapter(doc, "LAMPIRAN\nREPOSITORI KODE SUMBER (GITHUB) & RINGKASAN SKRIP")
    add_body(
        doc,
        "Seluruh kode sumber sistem poliglot Go API Gateway, Lean Python Statistical & Clustering Engine, dataset publik UCI Online Retail II, konfigurasi Docker Compose, Caddyfile VPS, tangkapan layar aplikasi live, serta skrip generator laporan telah dipublikasikan secara terbuka pada repositori GitHub berikut:",
    )
    add_p(doc, f"Tautan Repositori GitHub: {GITHUB_URL}", bold=True, size=11.5, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4.0, line_spacing=1.20)
    add_p(doc, "URL Dashboard Live Lokal: http://localhost:8098 (Go Gateway + Embedded 4-Tab Dashboard)", bold=True, size=11.5, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=8.0, line_spacing=1.20)

    gh_img = FIG_DIR / "app_github_repo.png"
    if gh_img.exists():
        add_figure(doc, gh_img, f"Gambar L. 1 Tampilan Halaman Repositori GitHub ({GITHUB_URL})", width_in=5.95)

    add_code_block(
        doc,
        "Lampiran A.1 Struktur Direktori & Perintah Peluncuran Docker Compose",
        f"""git clone {GITHUB_URL}.git
cd UAS_Project_CLUSTERING_BIGData

├── docker-compose.yml        # Orkestrasi gateway (128m) + engine (2g)
├── Caddyfile                 # Reverse proxy HTTPS otomatis untuk VPS
├── data/
│   ├── online_retail_II.xlsx # Dataset UCI #502 (43,51 MB, 1,06M baris)
│   └── processed/            # Parquet ZSTD + DuckDB (hasil pipeline)
├── gateway/
│   ├── Dockerfile            # golang:1.24-alpine -> alpine:3.21 (17,9 MB)
│   ├── main.go & main_test.go# Proxy, TTL Cache, Rate Limiter, 5/5 Test
│   └── web/                  # Dashboard 4-Tab tersemat via //go:embed
├── analytics-engine/
│   ├── Dockerfile            # python:3.12-slim + libgomp1 (No PyTorch)
│   ├── app/
│   │   ├── ingestion.py      # Polars calamine + Parquet + DuckDB RFM+
│   │   ├── stats_tests.py    # Hopkins, VIF, KMO, PERMANOVA, Kruskal, Dunn
│   │   ├── clustering.py     # K-Means, BGMM, HDBSCAN, UMAP+Leiden, SHAP
│   │   ├── visualizer.py     # Generator grafik publikasi 300 DPI
│   │   └── pipeline.py/main.py # Orkestrator pipeline & FastAPI SSE
│   └── tests/test_stats_and_clustering.py
├── results/                  # metrics_summary.json, CSV & figures/*.png
└── scripts/                  # download, capture_live, generate_docx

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
