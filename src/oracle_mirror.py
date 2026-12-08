"""Local SQLite Star Schema mirror for verifying Oracle SQL logic & reconciliation."""

from __future__ import annotations

import contextlib
import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd

from src.cleaning_pipeline import CleaningAudit
from src.config import RECONCILIATION_TOLERANCE_PCT, SQLITE_DB_PATH

SQLITE_DDL = """
PRAGMA foreign_keys = ON;

DROP VIEW IF EXISTS vw_reconciliation_audit;
DROP VIEW IF EXISTS vw_region_category_matrix;
DROP VIEW IF EXISTS vw_monthly_sales_trend;
DROP VIEW IF EXISTS vw_top_10_products;
DROP VIEW IF EXISTS vw_kpi_executive_summary;

DROP TABLE IF EXISTS fact_sales;
DROP TABLE IF EXISTS dim_ship_mode;
DROP TABLE IF EXISTS dim_geography;
DROP TABLE IF EXISTS dim_product;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS etl_quarantine_log;
DROP TABLE IF EXISTS stg_audit_baseline;

CREATE TABLE stg_audit_baseline (
    source_file TEXT PRIMARY KEY,
    raw_row_count INTEGER NOT NULL,
    raw_total_sales REAL NOT NULL
);

CREATE TABLE etl_quarantine_log (
    quarantine_id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_row_id TEXT,
    order_id TEXT,
    product_id TEXT,
    sales REAL,
    profit REAL,
    quarantine_reason TEXT NOT NULL
);

CREATE TABLE dim_date (
    date_key INTEGER PRIMARY KEY,
    full_date TEXT NOT NULL UNIQUE,
    year_num INTEGER NOT NULL,
    quarter_num INTEGER NOT NULL,
    quarter_label TEXT NOT NULL,
    month_num INTEGER NOT NULL,
    month_name TEXT NOT NULL,
    year_month TEXT NOT NULL,
    day_of_week TEXT NOT NULL,
    is_weekend INTEGER NOT NULL
);

CREATE TABLE dim_customer (
    customer_key INTEGER PRIMARY KEY,
    customer_id TEXT NOT NULL UNIQUE,
    customer_name TEXT NOT NULL,
    segment TEXT NOT NULL
);

CREATE TABLE dim_product (
    product_key INTEGER PRIMARY KEY,
    product_id TEXT NOT NULL,
    product_name TEXT NOT NULL,
    category TEXT NOT NULL,
    sub_category TEXT NOT NULL,
    UNIQUE (product_id, product_name, category, sub_category)
);

CREATE TABLE dim_geography (
    geo_key INTEGER PRIMARY KEY,
    country TEXT NOT NULL,
    region TEXT NOT NULL,
    state TEXT NOT NULL,
    city TEXT NOT NULL,
    postal_code TEXT NOT NULL,
    UNIQUE (country, region, state, city, postal_code)
);

CREATE TABLE dim_ship_mode (
    ship_mode_key INTEGER PRIMARY KEY,
    ship_mode TEXT NOT NULL UNIQUE,
    sales_channel TEXT NOT NULL,
    sla_window TEXT NOT NULL
);

CREATE TABLE fact_sales (
    sales_key INTEGER PRIMARY KEY,
    source_row_id INTEGER NOT NULL,
    order_id TEXT NOT NULL,
    order_date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
    ship_date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
    customer_key INTEGER NOT NULL REFERENCES dim_customer(customer_key),
    product_key INTEGER NOT NULL REFERENCES dim_product(product_key),
    geo_key INTEGER NOT NULL REFERENCES dim_geography(geo_key),
    ship_mode_key INTEGER NOT NULL REFERENCES dim_ship_mode(ship_mode_key),
    sales REAL NOT NULL CHECK (sales > 0),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    discount REAL NOT NULL CHECK (discount >= 0 AND discount <= 1),
    profit REAL NOT NULL,
    ship_days INTEGER NOT NULL CHECK (ship_days >= 0),
    is_loss_order INTEGER NOT NULL CHECK (is_loss_order IN (0, 1)),
    profit_margin_pct REAL NOT NULL
);

CREATE INDEX idx_fact_order_date ON fact_sales(order_date_key);
CREATE INDEX idx_fact_product ON fact_sales(product_key);
CREATE INDEX idx_fact_geo ON fact_sales(geo_key);
CREATE INDEX idx_fact_customer ON fact_sales(customer_key);
CREATE INDEX idx_fact_ship_mode ON fact_sales(ship_mode_key);

CREATE VIEW vw_kpi_executive_summary AS
SELECT
    COUNT(*) AS line_item_count,
    COUNT(DISTINCT f.order_id) AS total_orders,
    COUNT(DISTINCT f.customer_key) AS active_customers,
    ROUND(SUM(f.sales), 4) AS total_sales,
    ROUND(SUM(f.profit), 4) AS total_profit,
    ROUND(SUM(f.profit) / NULLIF(SUM(f.sales), 0) * 100.0, 4) AS profit_margin_pct,
    ROUND(SUM(f.sales) / COUNT(DISTINCT f.order_id), 4) AS average_order_value,
    SUM(f.quantity) AS total_units_sold,
    SUM(f.is_loss_order) AS loss_line_count,
    ROUND(AVG(f.is_loss_order) * 100.0, 4) AS loss_line_pct
FROM fact_sales f;

CREATE VIEW vw_top_10_products AS
SELECT * FROM (
    SELECT
        RANK() OVER (ORDER BY SUM(f.sales) DESC) AS product_rank,
        p.product_name,
        p.category,
        p.sub_category,
        ROUND(SUM(f.sales), 4) AS total_sales,
        ROUND(SUM(f.profit), 4) AS total_profit,
        SUM(f.quantity) AS units_sold,
        ROUND(SUM(f.profit) / NULLIF(SUM(f.sales), 0) * 100.0, 2) AS profit_margin_pct
    FROM fact_sales f
    JOIN dim_product p ON p.product_key = f.product_key
    GROUP BY p.product_name, p.category, p.sub_category
)
WHERE product_rank <= 10;

CREATE VIEW vw_monthly_sales_trend AS
WITH m AS (
    SELECT
        d.year_num,
        d.month_num,
        d.year_month,
        COUNT(DISTINCT f.order_id) AS orders,
        SUM(f.sales) AS monthly_sales,
        SUM(f.profit) AS monthly_profit,
        SUM(f.quantity) AS monthly_units
    FROM fact_sales f
    JOIN dim_date d ON d.date_key = f.order_date_key
    GROUP BY d.year_num, d.month_num, d.year_month
)
SELECT
    year_month,
    year_num,
    month_num,
    orders,
    ROUND(monthly_sales, 4) AS monthly_sales,
    ROUND(monthly_profit, 4) AS monthly_profit,
    monthly_units,
    ROUND(SUM(monthly_sales) OVER (PARTITION BY year_num ORDER BY month_num), 4) AS running_ytd_sales,
    ROUND(
        (monthly_sales - LAG(monthly_sales) OVER (ORDER BY year_month))
        / NULLIF(LAG(monthly_sales) OVER (ORDER BY year_month), 0) * 100.0,
        2
    ) AS mom_growth_pct
FROM m
ORDER BY year_month;

CREATE VIEW vw_region_category_matrix AS
SELECT
    g.region,
    g.state,
    p.category,
    p.sub_category,
    c.segment,
    sm.ship_mode,
    sm.sales_channel,
    d.year_num,
    d.year_month,
    COUNT(DISTINCT f.order_id) AS order_count,
    COUNT(*) AS line_count,
    ROUND(SUM(f.sales), 4) AS total_sales,
    ROUND(SUM(f.profit), 4) AS total_profit,
    SUM(f.quantity) AS total_units,
    SUM(f.is_loss_order) AS loss_lines
FROM fact_sales f
JOIN dim_date d ON d.date_key = f.order_date_key
JOIN dim_geography g ON g.geo_key = f.geo_key
JOIN dim_product p ON p.product_key = f.product_key
JOIN dim_customer c ON c.customer_key = f.customer_key
JOIN dim_ship_mode sm ON sm.ship_mode_key = f.ship_mode_key
GROUP BY
    g.region, g.state, p.category, p.sub_category,
    c.segment, sm.ship_mode, sm.sales_channel, d.year_num, d.year_month;
"""


def build_sqlite_warehouse(
    star_tables: dict[str, pd.DataFrame],
    quarantine_df: pd.DataFrame,
    audit: CleaningAudit,
    db_path: Path = SQLITE_DB_PATH,
) -> Path:
    """Populate a local SQLite Star Schema warehouse mirroring the Oracle SQL DDL."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with contextlib.closing(sqlite3.connect(db_path)) as conn:
        with conn:
            conn.executescript(SQLITE_DDL)

            pd.DataFrame(
                [
                    {
                        "source_file": audit.source_file,
                        "raw_row_count": audit.raw_row_count,
                        "raw_total_sales": audit.raw_parseable_total_sales,
                    }
                ]
            ).to_sql("stg_audit_baseline", conn, if_exists="append", index=False)

            if len(quarantine_df) > 0:
                q_export = pd.DataFrame(
                    {
                        "source_row_id": quarantine_df["Row ID"].astype(str),
                        "order_id": quarantine_df["Order ID"].astype(str),
                        "product_id": quarantine_df["Product ID"].astype(str),
                        "sales": pd.to_numeric(quarantine_df["Sales"], errors="coerce"),
                        "profit": pd.to_numeric(quarantine_df["Profit"], errors="coerce"),
                        "quarantine_reason": quarantine_df["quarantine_reason"].astype(str),
                    }
                )
                q_export.to_sql("etl_quarantine_log", conn, if_exists="append", index=False)

            for tbl_name in (
                "dim_date",
                "dim_customer",
                "dim_product",
                "dim_geography",
                "dim_ship_mode",
                "fact_sales",
            ):
                star_tables[tbl_name].to_sql(tbl_name, conn, if_exists="append", index=False)
    return db_path


def query_sql_warehouse(db_path: Path = SQLITE_DB_PATH) -> dict[str, Any]:
    """Run Star Schema analytical & reconciliation queries against the SQLite mirror."""
    with contextlib.closing(sqlite3.connect(db_path)) as conn:
        kpi_df = pd.read_sql_query("SELECT * FROM vw_kpi_executive_summary", conn)
        top10_df = pd.read_sql_query("SELECT * FROM vw_top_10_products", conn)
        monthly_df = pd.read_sql_query("SELECT * FROM vw_monthly_sales_trend", conn)
        region_df = pd.read_sql_query(
            """
            SELECT
                g.region,
                COUNT(*) AS line_items,
                COUNT(DISTINCT f.order_id) AS orders,
                ROUND(SUM(f.sales), 4) AS total_sales,
                ROUND(SUM(f.profit), 4) AS total_profit,
                ROUND(SUM(f.profit) / NULLIF(SUM(f.sales), 0) * 100.0, 2) AS profit_margin_pct
            FROM fact_sales f
            JOIN dim_geography g ON g.geo_key = f.geo_key
            GROUP BY g.region
            ORDER BY total_sales DESC
            """,
            conn,
        )
        baseline_df = pd.read_sql_query("SELECT * FROM stg_audit_baseline", conn)
        quar_df = pd.read_sql_query("SELECT * FROM etl_quarantine_log", conn)

    kpi_row = kpi_df.iloc[0].to_dict()
    base_row = baseline_df.iloc[0].to_dict()
    region_sum_sales = float(region_df["total_sales"].sum())
    fact_sales = float(kpi_row["total_sales"])
    raw_sales = float(base_row["raw_total_sales"])
    delta_pct_vs_raw = abs(fact_sales - raw_sales) / raw_sales * 100.0 if raw_sales else 0.0
    region_drift = abs(region_sum_sales - fact_sales)

    reconciliation = {
        "raw_csv_rows": int(base_row["raw_row_count"]),
        "quarantined_rows": int(len(quar_df)),
        "sql_fact_rows": int(kpi_row["line_item_count"]),
        "region_slice_rows": int(region_df["line_items"].sum()),
        "raw_csv_sales": round(raw_sales, 4),
        "quarantined_sales": round(float(quar_df["sales"].fillna(0).sum()), 4) if len(quar_df) else 0.0,
        "sql_fact_sales": round(fact_sales, 4),
        "region_slice_sales_sum": round(region_sum_sales, 4),
        "delta_pct_vs_raw": round(delta_pct_vs_raw, 6),
        "region_slice_drift": round(region_drift, 6),
        "tolerance_pct": RECONCILIATION_TOLERANCE_PCT,
        "status": (
            "PASS"
            if (
                delta_pct_vs_raw <= RECONCILIATION_TOLERANCE_PCT
                and region_drift < 0.01
                and (int(base_row["raw_row_count"]) - int(len(quar_df))) == int(kpi_row["line_item_count"])
            )
            else "FAIL"
        ),
    }

    return {
        "kpi": kpi_row,
        "top_10_products": top10_df,
        "monthly_trend": monthly_df,
        "region_summary": region_df,
        "reconciliation": reconciliation,
    }
