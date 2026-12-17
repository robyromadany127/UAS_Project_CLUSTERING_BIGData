"""High-speed out-of-core data ingestion and statistical RFM+ feature engineering via Polars & DuckDB."""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

import duckdb
import polars as pl
import psutil

DATA_DIR = Path(os.getenv("DATA_DIR", "/app/data"))
PROCESSED_DIR = DATA_DIR / "processed"
RAW_XLSX = DATA_DIR / "online_retail_II.xlsx"
CLEAN_PARQUET = PROCESSED_DIR / "transactions_clean.parquet"
FEATURES_PARQUET = PROCESSED_DIR / "customer_features.parquet"
DUCKDB_PATH = PROCESSED_DIR / "analytics.duckdb"


def _read_excel_sheets(xlsx_path: Path) -> pl.DataFrame:
    """Read both sheets of UCI Online Retail II using fast Rust calamine engine with openpyxl fallback."""
    sheets = ["Year 2009-2010", "Year 2010-2011"]
    frames: list[pl.DataFrame] = []
    for sheet in sheets:
        try:
            df = pl.read_excel(
                xlsx_path,
                sheet_name=sheet,
                engine="calamine",
                schema_overrides={
                    "Invoice": pl.Utf8,
                    "StockCode": pl.Utf8,
                    "Description": pl.Utf8,
                    "Quantity": pl.Float64,
                    "Price": pl.Float64,
                    "Customer ID": pl.Utf8,
                    "Country": pl.Utf8,
                },
            )
        except Exception:
            import pandas as pd

            pdf = pd.read_excel(xlsx_path, sheet_name=sheet, dtype={"Invoice": str, "StockCode": str, "Customer ID": str})
            df = pl.from_pandas(pdf)
        df = df.with_columns(
            pl.col("Invoice").cast(pl.Utf8),
            pl.col("StockCode").cast(pl.Utf8),
            pl.col("Description").cast(pl.Utf8),
            pl.col("Quantity").cast(pl.Float64),
            pl.col("InvoiceDate").cast(pl.Datetime("us")),
            pl.col("Price").cast(pl.Float64),
            pl.col("Customer ID").cast(pl.Utf8),
            pl.col("Country").cast(pl.Utf8),
            pl.lit(sheet).alias("source_sheet"),
        )
        frames.append(df)
    return pl.concat(frames, how="vertical")


def run_ingestion(xlsx_path: Path | None = None, row_limit: int | None = None) -> dict[str, Any]:
    """Ingest raw Excel data into Apache Parquet and aggregate customer RFM+ features using DuckDB."""
    t0 = time.perf_counter()
    src = xlsx_path or RAW_XLSX
    if not src.exists():
        raise FileNotFoundError(f"Dataset not found at {src}")

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    proc = psutil.Process()
    rss_start = proc.memory_info().rss / (1024 * 1024)

    raw_df = _read_excel_sheets(src)
    if row_limit is not None and row_limit < raw_df.height:
        raw_df = raw_df.head(row_limit)

    raw_rows = raw_df.height
    missing_customer = raw_df.filter(
        pl.col("Customer ID").is_null() | (pl.col("Customer ID").str.strip_chars() == "")
    ).height

    # Standardize Customer ID (remove trailing .0 from Excel float-string conversion)
    df_norm = raw_df.with_columns(
        pl.col("Customer ID").str.strip_chars().str.replace(r"\.0$", "").alias("customer_id"),
        pl.col("Invoice").str.strip_chars().alias("invoice"),
        pl.col("StockCode").str.strip_chars().alias("stock_code"),
        pl.col("Country").str.strip_chars().alias("country"),
    ).filter(pl.col("customer_id").is_not_null() & (pl.col("customer_id") != ""))

    rows_with_customer = df_norm.height
    exact_dups = df_norm.is_duplicated().sum()
    df_dedup = df_norm.unique(maintain_order=False)

    cancelled_rows = df_dedup.filter(
        pl.col("invoice").str.starts_with("C") | (pl.col("Quantity") <= 0)
    ).height
    invalid_price_rows = df_dedup.filter(pl.col("Price") <= 0).height

    # Keep clean valid rows (both completed and flagged cancellations for cancellation_rate calculation)
    df_valid_all = df_dedup.filter(pl.col("Price") > 0).with_columns(
        (pl.col("invoice").str.starts_with("C") | (pl.col("Quantity") <= 0)).alias("is_cancelled"),
        (pl.col("Quantity") * pl.col("Price")).alias("line_total"),
        pl.col("stock_code").str.slice(0, 3).alias("stock_prefix"),
    )

    clean_completed_rows = df_valid_all.filter(~pl.col("is_cancelled")).height
    df_valid_all.write_parquet(CLEAN_PARQUET, compression="zstd")

    # DuckDB out-of-core SQL aggregation to customer-level behavioral RFM+ matrix
    con = duckdb.connect(str(DUCKDB_PATH))
    con.execute("PRAGMA threads=4;")
    con.execute(
        f"""
        CREATE OR REPLACE TABLE transactions_clean AS
        SELECT * FROM read_parquet('{CLEAN_PARQUET.as_posix()}');
        """
    )

    con.execute(
        """
        CREATE OR REPLACE TABLE customer_features AS
        WITH ref_date AS (
            SELECT MAX(InvoiceDate) + INTERVAL '1 day' AS snapshot_ts
            FROM transactions_clean
            WHERE NOT is_cancelled
        ),
        inv_stats AS (
            SELECT
                customer_id,
                COUNT(DISTINCT invoice) AS total_invoices,
                COUNT(DISTINCT CASE WHEN is_cancelled THEN invoice END) AS cancelled_invoices
            FROM transactions_clean
            GROUP BY customer_id
        ),
        completed_base AS (
            SELECT
                customer_id,
                invoice,
                stock_code,
                stock_prefix,
                InvoiceDate,
                Quantity,
                Price,
                line_total
            FROM transactions_clean
            WHERE NOT is_cancelled AND Quantity > 0 AND Price > 0
        ),
        cat_counts AS (
            SELECT
                customer_id,
                stock_prefix,
                COUNT(*) AS cat_n,
                SUM(COUNT(*)) OVER (PARTITION BY customer_id) AS cust_n
            FROM completed_base
            GROUP BY customer_id, stock_prefix
        ),
        entropy_tbl AS (
            SELECT
                customer_id,
                -SUM((cat_n * 1.0 / cust_n) * LN(cat_n * 1.0 / cust_n)) AS basket_entropy
            FROM cat_counts
            GROUP BY customer_id
        ),
        order_items AS (
            SELECT
                customer_id,
                invoice,
                COUNT(DISTINCT stock_code) AS items_in_order
            FROM completed_base
            GROUP BY customer_id, invoice
        ),
        order_agg AS (
            SELECT
                customer_id,
                AVG(items_in_order) AS avg_items_per_order
            FROM order_items
            GROUP BY customer_id
        ),
        rfm_agg AS (
            SELECT
                c.customer_id,
                DATE_DIFF('day', MAX(c.InvoiceDate), (SELECT snapshot_ts FROM ref_date))::DOUBLE AS recency_days,
                COUNT(DISTINCT c.invoice)::DOUBLE AS frequency,
                SUM(c.line_total)::DOUBLE AS monetary,
                (SUM(c.line_total) / NULLIF(COUNT(DISTINCT c.invoice), 0))::DOUBLE AS avg_order_value,
                (DATE_DIFF('day', MIN(c.InvoiceDate), MAX(c.InvoiceDate)) + 1)::DOUBLE AS tenure_days,
                COUNT(*)::DOUBLE AS total_line_items
            FROM completed_base c
            GROUP BY c.customer_id
        )
        SELECT
            r.customer_id,
            r.recency_days,
            r.frequency,
            r.monetary,
            r.avg_order_value,
            r.tenure_days,
            COALESCE(e.basket_entropy, 0.0)::DOUBLE AS basket_entropy,
            COALESCE(o.avg_items_per_order, 1.0)::DOUBLE AS avg_items_per_order,
            COALESCE(i.cancelled_invoices * 1.0 / NULLIF(i.total_invoices, 0), 0.0)::DOUBLE AS cancellation_rate,
            r.total_line_items
        FROM rfm_agg r
        LEFT JOIN entropy_tbl e ON r.customer_id = e.customer_id
        LEFT JOIN order_agg o ON r.customer_id = o.customer_id
        LEFT JOIN inv_stats i ON r.customer_id = i.customer_id
        WHERE r.monetary > 0 AND r.frequency >= 1;
        """
    )

    con.execute(f"COPY customer_features TO '{FEATURES_PARQUET.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD);")
    n_customers = con.execute("SELECT COUNT(*) FROM customer_features;").fetchone()[0]
    date_bounds = con.execute(
        "SELECT MIN(InvoiceDate)::VARCHAR, MAX(InvoiceDate)::VARCHAR FROM transactions_clean WHERE NOT is_cancelled;"
    ).fetchone()
    n_countries = con.execute("SELECT COUNT(DISTINCT country) FROM transactions_clean;").fetchone()[0]
    con.close()

    elapsed = time.perf_counter() - t0
    rss_end = proc.memory_info().rss / (1024 * 1024)
    parquet_mb = CLEAN_PARQUET.stat().st_size / (1024 * 1024)
    feat_mb = FEATURES_PARQUET.stat().st_size / (1024 * 1024)

    return {
        "raw_rows": int(raw_rows),
        "missing_customer_rows": int(missing_customer),
        "rows_with_customer": int(rows_with_customer),
        "exact_duplicates_removed": int(exact_dups),
        "cancelled_or_nonpos_qty_rows": int(cancelled_rows),
        "invalid_price_rows": int(invalid_price_rows),
        "clean_completed_rows": int(clean_completed_rows),
        "unique_customers": int(n_customers),
        "unique_countries": int(n_countries),
        "date_min": date_bounds[0],
        "date_max": date_bounds[1],
        "raw_xlsx_mb": round(src.stat().st_size / (1024 * 1024), 2),
        "clean_parquet_mb": round(parquet_mb, 2),
        "features_parquet_mb": round(feat_mb, 3),
        "ingestion_seconds": round(elapsed, 3),
        "rss_start_mib": round(rss_start, 2),
        "rss_end_mib": round(rss_end, 2),
    }
