"""Automated QA, Cleaning, Star Schema, Reconciliation & Artifact Tests."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.analytics import (
    compute_kpis,
    get_monthly_trend,
    get_regional_performance,
    get_top_n_products,
)
from src.cleaning_pipeline import (
    build_star_schema_tables,
    clean_sales_dataframe,
    create_dirty_test_fixture,
    load_raw_csv,
)
from src.config import (
    DIRTY_FIXTURE_PATH,
    ORACLE_SQL_DIR,
    RAW_CSV_PATH,
    RECONCILIATION_TOLERANCE_PCT,
    VALID_REGIONS,
)
from src.oracle_mirror import build_sqlite_warehouse, query_sql_warehouse


class TestSalesPerformancePipeline(unittest.TestCase):
    """End-to-end verification covering cleaning, Star Schema, SQL, and Power BI PBIP."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.raw_df = load_raw_csv(RAW_CSV_PATH)
        cls.clean_df, cls.quarantine_df, cls.audit = clean_sales_dataframe(
            cls.raw_df, source_name=RAW_CSV_PATH.name
        )
        cls.star_tables = build_star_schema_tables(cls.clean_df)
        cls.test_db = PROJECT_ROOT / "data" / "processed" / "test_sales_warehouse.db"
        build_sqlite_warehouse(cls.star_tables, cls.quarantine_df, cls.audit, cls.test_db)
        cls.sql_results = query_sql_warehouse(cls.test_db)

    @classmethod
    def tearDownClass(cls) -> None:
        if cls.test_db.exists():
            cls.test_db.unlink()

    def test_reconciliation_within_tolerance_and_zero_sql_drift(self) -> None:
        recon = self.sql_results["reconciliation"]
        self.assertEqual(recon["status"], "PASS")
        self.assertLessEqual(recon["delta_pct_vs_raw"], RECONCILIATION_TOLERANCE_PCT)
        self.assertAlmostEqual(recon["sql_fact_sales"], float(self.clean_df["Sales"].sum()), places=2)
        self.assertEqual(recon["raw_csv_rows"] - recon["quarantined_rows"], recon["sql_fact_rows"])

    def test_star_schema_prevents_sku_and_zip_fanout(self) -> None:
        # 32 Product IDs share multiple names -> DIM_PRODUCT must have 1,894 unique tuples
        self.assertEqual(len(self.star_tables["dim_product"]), 1894)
        self.assertEqual(len(self.star_tables["fact_sales"]), len(self.clean_df))
        self.assertAlmostEqual(
            float(self.star_tables["fact_sales"]["sales"].sum()),
            float(self.clean_df["Sales"].sum()),
            places=2,
        )

    def test_region_slicer_sum_equals_grand_total(self) -> None:
        reg_df = get_regional_performance(self.clean_df)
        self.assertEqual(set(reg_df["Region"]), VALID_REGIONS)
        self.assertAlmostEqual(
            float(reg_df["Total_Sales"].sum()),
            float(self.clean_df["Sales"].sum()),
            places=1,
        )
        sql_reg = self.sql_results["region_summary"]
        self.assertAlmostEqual(
            float(sql_reg["total_sales"].sum()),
            float(self.sql_results["kpi"]["total_sales"]),
            places=2,
        )

    def test_top_10_products_and_monthly_trend_parity_with_sql(self) -> None:
        py_top10 = get_top_n_products(self.clean_df, 10)
        sql_top10 = self.sql_results["top_10_products"]
        self.assertEqual(len(py_top10), 10)
        self.assertEqual(list(py_top10["Product Name"]), list(sql_top10["product_name"]))
        self.assertEqual(py_top10.iloc[0]["Product Name"], "Canon imageCLASS 2200 Advanced Copier")

        py_monthly = get_monthly_trend(self.clean_df)
        sql_monthly = self.sql_results["monthly_trend"]
        self.assertEqual(len(py_monthly), 48)
        self.assertEqual(list(py_monthly["Order YearMonth"]), list(sql_monthly["year_month"]))
        max_diff = float((py_monthly["Monthly_Sales"] - sql_monthly["monthly_sales"]).abs().max())
        self.assertLess(max_diff, 0.02)

    def test_kpis_meet_minimum_count(self) -> None:
        kpis = compute_kpis(self.clean_df)
        self.assertGreaterEqual(len(kpis), 5)
        self.assertEqual(kpis["total_orders"], 5009)
        self.assertGreater(kpis["total_sales"], 2_290_000)

    def test_dirty_batch_nulls_duplicates_negatives_and_formats(self) -> None:
        fixture_path = create_dirty_test_fixture(RAW_CSV_PATH, DIRTY_FIXTURE_PATH)
        dirty_raw = load_raw_csv(fixture_path)
        d_clean, d_quar, d_audit = clean_sales_dataframe(dirty_raw, source_name=fixture_path.name)

        self.assertEqual(d_audit.raw_row_count, 116)
        self.assertEqual(d_audit.clean_row_count, 104)
        self.assertEqual(d_audit.total_quarantined_rows, 12)

        reasons = d_quar["quarantine_reason"].value_counts().to_dict()
        self.assertEqual(reasons["NULL_REQUIRED_FIELD"], 3)
        self.assertEqual(reasons["NEGATIVE_OR_ZERO_SALES_OR_QTY"], 3)
        self.assertEqual(reasons["DATA_FORMAT_OR_RANGE_ERROR"], 2)
        self.assertEqual(reasons["SHIP_DATE_BEFORE_ORDER_DATE"], 1)
        self.assertEqual(reasons["INVALID_REGION"], 1)
        self.assertEqual(reasons["EXACT_DUPLICATE_ROW"], 1)
        self.assertEqual(reasons["BUSINESS_KEY_DUPLICATE_ROW"], 1)

        # Valid messy-format rows survived and normalized cleanly
        fmt1 = d_clean.loc[d_clean["Order ID"] == "CA-2017-FMT001"].iloc[0]
        self.assertEqual(fmt1["Region"], "South")
        self.assertAlmostEqual(float(fmt1["Sales"]), 261.96, places=2)

        fmt2 = d_clean.loc[d_clean["Order ID"] == "CA-2017-FMT002"].iloc[0]
        self.assertEqual(fmt2["Postal Code"], "05401")
        self.assertEqual(fmt2["Category"], "Furniture")

        zip3 = d_clean.loc[d_clean["Order ID"] == "CA-2017-ZIP003"].iloc[0]
        self.assertEqual(zip3["Postal Code"], "00000")

        # Valid negative profit row is retained and flagged as loss order
        loss4 = d_clean.loc[d_clean["Order ID"] == "CA-2017-LOSS04"].iloc[0]
        self.assertEqual(int(loss4["Is Loss Order"]), 1)
        self.assertLess(float(loss4["Profit"]), 0)

    def test_oracle_sql_and_powerbi_pbip_artifacts_valid(self) -> None:
        required_sql = [
            "01_ddl_star_schema.sql",
            "02_superstore_stg.ctl",
            "02_load_and_transform.sql",
            "03_analytical_queries.sql",
            "04_views_and_reconciliation.sql",
        ]
        for fname in required_sql:
            fpath = ORACLE_SQL_DIR / fname
            self.assertTrue(fpath.exists(), f"Missing Oracle file: {fname}")

        q_sql = (ORACLE_SQL_DIR / "03_analytical_queries.sql").read_text(encoding="utf-8")
        for keyword in ("JOIN", "GROUP BY", "ROLLUP", "RANK()", "LAG(", "OVER ("):
            self.assertIn(keyword, q_sql)

        pbip_dir = PROJECT_ROOT / "powerbi"
        model_bim = json.loads(
            (pbip_dir / "SalesPerformanceDashboard.SemanticModel" / "model.bim").read_text(encoding="utf-8")
        )
        measures_tbl = [t for t in model_bim["model"]["tables"] if t["name"] == "_Measures"][0]
        self.assertGreaterEqual(len(measures_tbl["measures"]), 5)

        report_json = json.loads(
            (pbip_dir / "SalesPerformanceDashboard.Report" / "report.json").read_text(encoding="utf-8")
        )
        all_visuals = [v for s in report_json["sections"] for v in s["visualContainers"]]
        slicers = [v for v in all_visuals if '"visualType": "slicer"' in v["config"]]
        cards = [v for v in all_visuals if '"visualType": "card"' in v["config"]]
        self.assertGreaterEqual(len(slicers), 3)
        self.assertGreaterEqual(len(cards), 5)


if __name__ == "__main__":
    unittest.main()
