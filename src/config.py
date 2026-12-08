"""Project-wide configuration, paths, schema rules, and KPI thresholds."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_RAW_DIR = PROJECT_ROOT / "data" / "raw"
DATA_FIXTURES_DIR = PROJECT_ROOT / "data" / "test_fixtures"
DATA_PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_FIGURES_DIR = PROJECT_ROOT / "outputs" / "figures"
OUTPUT_REPORTS_DIR = PROJECT_ROOT / "outputs" / "reports"
DOCS_DIR = PROJECT_ROOT / "docs"
ORACLE_SQL_DIR = PROJECT_ROOT / "sql" / "oracle"

RAW_CSV_PATH = DATA_RAW_DIR / "kaggle_superstore.csv"
DIRTY_FIXTURE_PATH = DATA_FIXTURES_DIR / "dirty_retail_test_batch.csv"
SQLITE_DB_PATH = DATA_PROCESSED_DIR / "sales_warehouse.db"

RECONCILIATION_TOLERANCE_PCT = 0.1  # Measurable acceptance criteria: <= 0.1%

EXPECTED_RAW_COLUMNS = [
    "Row ID",
    "Order ID",
    "Order Date",
    "Ship Date",
    "Ship Mode",
    "Customer ID",
    "Customer Name",
    "Segment",
    "Country",
    "City",
    "State",
    "Postal Code",
    "Region",
    "Product ID",
    "Category",
    "Sub-Category",
    "Product Name",
    "Sales",
    "Quantity",
    "Discount",
    "Profit",
]

REQUIRED_NON_NULL_COLUMNS = [
    "Order ID",
    "Order Date",
    "Ship Date",
    "Ship Mode",
    "Customer ID",
    "Customer Name",
    "Segment",
    "Region",
    "State",
    "City",
    "Product ID",
    "Category",
    "Sub-Category",
    "Product Name",
    "Sales",
    "Quantity",
    "Discount",
    "Profit",
]

VALID_REGIONS = {"West", "East", "Central", "South"}
VALID_CATEGORIES = {"Technology", "Furniture", "Office Supplies"}
VALID_SEGMENTS = {"Consumer", "Corporate", "Home Office"}

SHIP_MODE_CHANNEL_META = {
    "Same Day": ("Express E-Commerce", "0 Days (Same-Day)"),
    "First Class": ("Priority Direct", "1-3 Days"),
    "Second Class": ("Standard E-Commerce", "3-5 Days"),
    "Standard Class": ("Economy Retail", "5-7 Days"),
}

BUSINESS_KEY_COLS = [
    "Order ID",
    "Product ID",
    "Sales",
    "Quantity",
    "Discount",
    "Profit",
]
