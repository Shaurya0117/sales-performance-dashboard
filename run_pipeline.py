"""End-to-End CLI Pipeline for Sales Performance Dashboard."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.cleaning_pipeline import (
    build_star_schema_tables,
    clean_sales_dataframe,
    create_dirty_test_fixture,
    export_processed_outputs,
    load_raw_csv,
)
from src.config import DIRTY_FIXTURE_PATH, RAW_CSV_PATH
from src.oracle_mirror import build_sqlite_warehouse, query_sql_warehouse
from src.reporting import (
    export_excel_kpi_workbook,
    write_data_quality_report,
    write_executive_insights,
)
from src.visualizations import generate_all_charts


def main(raw_csv: Path = RAW_CSV_PATH) -> int:
    """Execute full cleaning, Star Schema build, SQL reconciliation, charts, and reports."""
    print(f"[1/6] Loading raw retail CSV: {raw_csv}")
    raw_df = load_raw_csv(raw_csv)

    print("[2/6] Running pandas cleaning, remediation & quarantine pipeline...")
    clean_df, quarantine_df, prod_audit = clean_sales_dataframe(raw_df, source_name=raw_csv.name)
    star_tables = build_star_schema_tables(clean_df)
    export_processed_outputs(clean_df, quarantine_df, star_tables, prod_audit)

    print("[3/6] Loading local SQLite Star Schema mirror & running SQL reconciliation...")
    build_sqlite_warehouse(star_tables, quarantine_df, prod_audit)
    sql_results = query_sql_warehouse()
    recon = sql_results["reconciliation"]

    print("[4/6] Running Dirty-Batch QA stress test...")
    fixture_path = create_dirty_test_fixture(raw_csv, DIRTY_FIXTURE_PATH)
    dirty_raw = load_raw_csv(fixture_path)
    _, dirty_quarantine, dirty_audit = clean_sales_dataframe(dirty_raw, source_name=fixture_path.name)

    print("[5/6] Generating 300-DPI executive charts & Star Schema diagram...")
    charts = generate_all_charts(clean_df, recon)

    print("[6/6] Exporting Excel KPI workbook, Data Quality Report & Executive Insights...")
    xlsx_path = export_excel_kpi_workbook(clean_df, recon)
    dq_path = write_data_quality_report(
        prod_audit, quarantine_df, dirty_audit, dirty_quarantine, recon
    )
    ins_path = write_executive_insights(clean_df)

    print("\n=== Pipeline Verification Summary ===")
    print(f"Raw Rows: {recon['raw_csv_rows']:,} | Quarantined Dups: {recon['quarantined_rows']:,} | Clean/SQL Fact Rows: {recon['sql_fact_rows']:,}")
    print(f"Raw Un-Dedup Sales:  ₹{recon['raw_csv_sales']:,.2f}")
    print(f"Dedup Source Sales:  ₹{recon['dedup_source_sales']:,.2f}")
    print(f"SQL Fact Sales:      ₹{recon['sql_fact_sales']:,.2f} (Delta: {recon['delta_pct_vs_dedup_source']:.6f}%)")
    print(f"Region Slice Sum:    ₹{recon['region_slice_sales_sum']:,.2f} (Drift: ₹{recon['region_slice_drift']:.4f})")
    print(f"Reconciliation Gate: {recon['status']} (Tolerance <= {recon['tolerance_pct']}%)")
    print(f"Charts generated:    {len(charts)} files")
    print(f"Excel KPI report:    {xlsx_path}")
    print(f"Data Quality Doc:    {dq_path}")
    print(f"Insights Doc:        {ins_path}")
    return 0 if recon["status"] == "PASS" else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Sales Performance Dashboard ETL & Analytics Pipeline.")
    parser.add_argument("--raw-csv", type=Path, default=RAW_CSV_PATH, help="Path to raw retail CSV")
    args = parser.parse_args()
    raise SystemExit(main(args.raw_csv))
