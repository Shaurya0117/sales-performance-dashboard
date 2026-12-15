"""Project-wide configuration, paths, schema rules, and reconciliation thresholds."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_RAW_DIR = PROJECT_ROOT / "data" / "raw"
DATA_FIXTURES_DIR = PROJECT_ROOT / "data" / "test_fixtures"
DATA_PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_FIGURES_DIR = PROJECT_ROOT / "outputs" / "figures"
OUTPUT_REPORTS_DIR = PROJECT_ROOT / "outputs" / "reports"
DOCS_DIR = PROJECT_ROOT / "docs"
ORACLE_SQL_DIR = PROJECT_ROOT / "sql" / "oracle"

RAW_CSV_PATH = DATA_RAW_DIR / "retail_customer_sales_dataset.csv"
DIRTY_FIXTURE_PATH = DATA_FIXTURES_DIR / "dirty_retail_test_batch.csv"
SQLITE_DB_PATH = DATA_PROCESSED_DIR / "sales_warehouse.db"

RECONCILIATION_TOLERANCE_PCT = 0.1  # Measurable acceptance criteria: <= 0.1%
CURRENCY_SYMBOL = "₹"

EXPECTED_RAW_COLUMNS = [
    "Transaction_ID",
    "Customer_ID",
    "Order_Date",
    "Delivery_Date",
    "Age",
    "Gender",
    "Income",
    "Region",
    "State",
    "City",
    "Customer_Segment",
    "Product_Category",
    "Product",
    "Quantity",
    "Unit_Price",
    "Discount",
    "Sales",
    "Cost",
    "Profit",
    "Payment_Method",
    "Delivery_Mode",
    "Customer_Rating",
    "Satisfaction_Level",
    "Returned",
]

REQUIRED_NON_NULL_COLUMNS = [
    "Transaction_ID",
    "Customer_ID",
    "Order_Date",
    "Region",
    "State",
    "City",
    "Customer_Segment",
    "Product_Category",
    "Product",
    "Quantity",
    "Unit_Price",
    "Sales",
    "Cost",
    "Profit",
    "Payment_Method",
    "Delivery_Mode",
    "Returned",
]

VALID_REGIONS = {"North", "South", "East", "West"}
VALID_GENDERS = {"Male", "Female"}
VALID_CATEGORIES = {"Electronics", "Furniture", "Clothing", "Grocery", "Office Supplies"}
VALID_SEGMENTS = {"Consumer", "Corporate", "Home Office"}
VALID_DELIVERY_MODES = {"Standard", "Express", "Same-Day"}

DELIVERY_SLA_DAYS = {
    "Same-Day": 1,
    "Express": 3,
    "Standard": 7,
}
