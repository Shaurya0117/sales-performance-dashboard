"""Retail & E-Commerce Sales Cleaning Pipeline and Star Schema Builder."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.config import (
    BUSINESS_KEY_COLS,
    DATA_PROCESSED_DIR,
    EXPECTED_RAW_COLUMNS,
    RAW_CSV_PATH,
    RECONCILIATION_TOLERANCE_PCT,
    REQUIRED_NON_NULL_COLUMNS,
    SHIP_MODE_CHANNEL_META,
    VALID_CATEGORIES,
    VALID_REGIONS,
    VALID_SEGMENTS,
)

REGION_LOOKUP = {r.lower(): r for r in VALID_REGIONS}
CATEGORY_LOOKUP = {c.lower(): c for c in VALID_CATEGORIES}
SEGMENT_LOOKUP = {s.lower(): s for s in VALID_SEGMENTS}
SHIP_MODE_LOOKUP = {k.lower(): k for k in SHIP_MODE_CHANNEL_META}

DATE_FORMATS = (
    "%m/%d/%Y",
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%d-%b-%Y",
    "%m-%d-%Y",
    "%d/%m/%Y",
)


@dataclass
class CleaningAudit:
    """Structured data-quality and reconciliation metrics for a cleaning run."""

    source_file: str
    raw_row_count: int
    raw_parseable_total_sales: float
    null_required_quarantined: int
    format_error_quarantined: int
    negative_or_zero_sales_quarantined: int
    invalid_ship_date_quarantined: int
    invalid_region_quarantined: int
    exact_row_duplicates_removed: int
    business_key_duplicates_removed: int
    total_quarantined_rows: int
    quarantined_sales_sum: float
    missing_postal_imputed: int
    strings_standardized: int
    negative_profit_rows_retained: int
    clean_row_count: int
    clean_total_sales: float
    clean_total_profit: float
    clean_total_quantity: int
    distinct_orders: int
    sales_delta_vs_raw: float
    sales_delta_pct_vs_raw: float
    within_tolerance: bool


def load_raw_csv(csv_path: Path | str = RAW_CSV_PATH) -> pd.DataFrame:
    """Load a raw retail CSV with encoding fallback while preserving Postal Code zeros."""
    path = Path(csv_path)
    last_err: Exception | None = None
    for enc in ("utf-8-sig", "utf-8", "latin1", "cp1252"):
        try:
            df = pd.read_csv(
                path,
                encoding=enc,
                dtype={"Row ID": str, "Postal Code": str},
                keep_default_na=True,
            )
            missing_cols = [c for c in EXPECTED_RAW_COLUMNS if c not in df.columns]
            if missing_cols:
                raise ValueError(f"Missing expected columns: {missing_cols}")
            return df
        except UnicodeDecodeError as exc:
            last_err = exc
    raise RuntimeError(f"Failed to read {path}: {last_err}")


def parse_currency_or_float(val: Any) -> float:
    """Normalize numeric/currency strings like '$1,249.99' or '(450.00)' into float."""
    if pd.isna(val):
        return np.nan
    if isinstance(val, (int, float, np.number)):
        return float(val)
    text = str(val).strip()
    if not text or text.lower() in {"nan", "null", "none", "n/a", "-"}:
        return np.nan
    negative = False
    if text.startswith("(") and text.endswith(")"):
        negative = True
        text = text[1:-1].strip()
    cleaned = re.sub(r"[\$,\s]", "", text)
    try:
        num = float(cleaned)
        return -abs(num) if negative else num
    except ValueError:
        return np.nan


def parse_flexible_date(series: pd.Series) -> pd.Series:
    """Parse multi-format date strings cleanly while turning invalid dates into NaT."""
    cleaned = series.astype("string").str.strip()
    result = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    remaining = cleaned.notna() & (cleaned != "")
    for fmt in DATE_FORMATS:
        if not remaining.any():
            break
        parsed = pd.to_datetime(cleaned[remaining], format=fmt, errors="coerce")
        hit = parsed.notna()
        result.loc[parsed.index[hit]] = parsed[hit]
        remaining.loc[parsed.index[hit]] = False
    return result


def _canonicalize_column(
    series: pd.Series, lookup: dict[str, str]
) -> tuple[pd.Series, int]:
    """Trim whitespace and normalize case via canonical domain mapping."""
    orig = series.astype("string")
    trimmed = orig.str.strip()
    mapped = trimmed.str.lower().map(lookup).fillna(trimmed)
    changed = int((orig.fillna("") != mapped.fillna("")).sum())
    return mapped, changed


def _clean_postal_code(series: pd.Series) -> tuple[pd.Series, int]:
    """Zero-pad US 5-digit ZIP codes and impute missing codes with '00000'."""
    s = series.astype("string").str.strip()
    s = s.str.replace(r"\.0$", "", regex=True)
    missing_mask = s.isna() | (s == "") | (s.str.lower() == "nan")
    imputed_count = int(missing_mask.sum())
    s = s.where(~missing_mask, "00000")
    s = s.apply(lambda x: x.zfill(5) if isinstance(x, str) and x.isdigit() and len(x) <= 5 else x)
    return s, imputed_count


def clean_sales_dataframe(
    raw_df: pd.DataFrame, source_name: str = "kaggle_superstore.csv"
) -> tuple[pd.DataFrame, pd.DataFrame, CleaningAudit]:
    """Clean raw sales orders, quarantine defective rows, and compute audit metrics."""
    df = raw_df.copy()
    df["_source_row_num"] = np.arange(1, len(df) + 1)
    raw_row_count = len(df)

    # Parse Sales early for raw reconciliation baseline across parseable rows
    raw_sales_parsed = df["Sales"].apply(parse_currency_or_float)
    raw_parseable_total_sales = float(raw_sales_parsed.dropna().sum())

    quarantine_parts: list[pd.DataFrame] = []

    def _quarantine(mask: pd.Series, reason: str) -> int:
        nonlocal df
        if not mask.any():
            return 0
        flagged = df.loc[mask].copy()
        flagged["quarantine_reason"] = reason
        quarantine_parts.append(flagged)
        df = df.loc[~mask].copy()
        return len(flagged)

    # 1. Trim and standardize categorical strings
    strings_standardized = 0
    for col in (
        "Row ID",
        "Order ID",
        "Customer ID",
        "Customer Name",
        "Country",
        "City",
        "State",
        "Product ID",
        "Sub-Category",
        "Product Name",
    ):
        orig = df[col].astype("string")
        trimmed = orig.str.strip()
        strings_standardized += int((orig.fillna("") != trimmed.fillna("")).sum())
        df[col] = trimmed

    for col, lookup in (
        ("Region", REGION_LOOKUP),
        ("Category", CATEGORY_LOOKUP),
        ("Segment", SEGMENT_LOOKUP),
        ("Ship Mode", SHIP_MODE_LOOKUP),
    ):
        df[col], chg = _canonicalize_column(df[col], lookup)
        strings_standardized += chg

    df["Postal Code"], missing_postal_imputed = _clean_postal_code(df["Postal Code"])

    # Treat empty strings in required text columns as null
    for col in REQUIRED_NON_NULL_COLUMNS:
        if df[col].dtype == object or str(df[col].dtype) == "string":
            empty_mask = df[col].astype("string").str.strip().isin(["", "nan", "None", "NULL"])
            df.loc[empty_mask, col] = np.nan

    # 2. Quarantine null required fields
    null_mask = df[REQUIRED_NON_NULL_COLUMNS].isna().any(axis=1)
    null_quarantined = _quarantine(null_mask, "NULL_REQUIRED_FIELD")

    # 3. Parse numeric & date fields and quarantine format errors
    df["_sales_num"] = df["Sales"].apply(parse_currency_or_float)
    df["_qty_num"] = df["Quantity"].apply(parse_currency_or_float)
    df["_disc_num"] = df["Discount"].apply(parse_currency_or_float)
    df["_profit_num"] = df["Profit"].apply(parse_currency_or_float)
    df["_order_dt"] = parse_flexible_date(df["Order Date"])
    df["_ship_dt"] = parse_flexible_date(df["Ship Date"])

    fmt_mask = (
        df["_sales_num"].isna()
        | df["_qty_num"].isna()
        | df["_disc_num"].isna()
        | df["_profit_num"].isna()
        | df["_order_dt"].isna()
        | df["_ship_dt"].isna()
        | (df["_disc_num"] < 0.0)
        | (df["_disc_num"] > 1.0)
        | (df["_qty_num"] % 1 != 0)
    )
    format_quarantined = _quarantine(fmt_mask, "DATA_FORMAT_OR_RANGE_ERROR")

    # Assign clean typed columns
    df["Sales"] = df.pop("_sales_num").astype(float)
    df["Quantity"] = df.pop("_qty_num").astype(int)
    df["Discount"] = df.pop("_disc_num").astype(float)
    df["Profit"] = df.pop("_profit_num").astype(float)
    df["Order Date"] = df.pop("_order_dt")
    df["Ship Date"] = df.pop("_ship_dt")

    # 4. Quarantine negative or zero revenue / quantity
    neg_sales_mask = (df["Sales"] <= 0.0) | (df["Quantity"] <= 0)
    neg_sales_quarantined = _quarantine(neg_sales_mask, "NEGATIVE_OR_ZERO_SALES_OR_QTY")

    # 5. Quarantine Ship Date earlier than Order Date
    bad_ship_mask = df["Ship Date"] < df["Order Date"]
    bad_ship_quarantined = _quarantine(bad_ship_mask, "SHIP_DATE_BEFORE_ORDER_DATE")

    # 6. Quarantine unrecognized Regions
    bad_region_mask = ~df["Region"].isin(VALID_REGIONS)
    bad_region_quarantined = _quarantine(bad_region_mask, "INVALID_REGION")

    # 7. Exact duplicate row removal (all original business columns except internal index)
    orig_cols = [c for c in EXPECTED_RAW_COLUMNS if c in df.columns]
    exact_dup_mask = df.duplicated(subset=orig_cols, keep="first")
    exact_dups_removed = _quarantine(exact_dup_mask, "EXACT_DUPLICATE_ROW")

    # 8. Business-key duplicate removal (excluding Row ID — catches Row ID 3407)
    biz_dup_mask = df.duplicated(subset=BUSINESS_KEY_COLS, keep="first")
    biz_dups_removed = _quarantine(biz_dup_mask, "BUSINESS_KEY_DUPLICATE_ROW")

    # 9. Derived retail & e-commerce analytical fields
    df["Row ID"] = pd.to_numeric(df["Row ID"], errors="coerce").fillna(df["_source_row_num"]).astype(int)
    df["Country"] = df["Country"].fillna("United States")
    df["Order Year"] = df["Order Date"].dt.year
    df["Order Quarter"] = df["Order Date"].dt.to_period("Q").astype(str)
    df["Order Month Num"] = df["Order Date"].dt.month
    df["Order YearMonth"] = df["Order Date"].dt.strftime("%Y-%m")
    df["Ship Days"] = (df["Ship Date"] - df["Order Date"]).dt.days
    df["Is Loss Order"] = (df["Profit"] < 0).astype(int)
    df["Profit Margin Pct"] = np.where(df["Sales"] > 0, (df["Profit"] / df["Sales"]) * 100.0, 0.0)
    df["Sales Channel"] = df["Ship Mode"].map(lambda m: SHIP_MODE_CHANNEL_META.get(m, ("Standard Retail", "3-5 Days"))[0])
    df["SLA Window"] = df["Ship Mode"].map(lambda m: SHIP_MODE_CHANNEL_META.get(m, ("Standard Retail", "3-5 Days"))[1])

    clean_df = df.drop(columns=["_source_row_num"]).reset_index(drop=True)
    quarantine_df = (
        pd.concat(quarantine_parts, ignore_index=True)
        if quarantine_parts
        else pd.DataFrame(columns=[*EXPECTED_RAW_COLUMNS, "_source_row_num", "quarantine_reason"])
    )

    quarantined_sales_sum = float(
        quarantine_df["Sales"].apply(parse_currency_or_float).dropna().sum()
    ) if len(quarantine_df) else 0.0

    clean_total_sales = float(clean_df["Sales"].sum())
    sales_delta = clean_total_sales - raw_parseable_total_sales
    sales_delta_pct = (
        abs(sales_delta) / raw_parseable_total_sales * 100.0
        if raw_parseable_total_sales > 0
        else 0.0
    )

    audit = CleaningAudit(
        source_file=source_name,
        raw_row_count=raw_row_count,
        raw_parseable_total_sales=round(raw_parseable_total_sales, 4),
        null_required_quarantined=null_quarantined,
        format_error_quarantined=format_quarantined,
        negative_or_zero_sales_quarantined=neg_sales_quarantined,
        invalid_ship_date_quarantined=bad_ship_quarantined,
        invalid_region_quarantined=bad_region_quarantined,
        exact_row_duplicates_removed=exact_dups_removed,
        business_key_duplicates_removed=biz_dups_removed,
        total_quarantined_rows=len(quarantine_df),
        quarantined_sales_sum=round(quarantined_sales_sum, 4),
        missing_postal_imputed=missing_postal_imputed,
        strings_standardized=strings_standardized,
        negative_profit_rows_retained=int(clean_df["Is Loss Order"].sum()),
        clean_row_count=len(clean_df),
        clean_total_sales=round(clean_total_sales, 4),
        clean_total_profit=round(float(clean_df["Profit"].sum()), 4),
        clean_total_quantity=int(clean_df["Quantity"].sum()),
        distinct_orders=int(clean_df["Order ID"].nunique()),
        sales_delta_vs_raw=round(sales_delta, 4),
        sales_delta_pct_vs_raw=round(sales_delta_pct, 6),
        within_tolerance=bool(sales_delta_pct <= RECONCILIATION_TOLERANCE_PCT),
    )
    return clean_df, quarantine_df, audit


def build_star_schema_tables(clean_df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Construct Kimball Star Schema dimension and fact DataFrames with surrogate keys."""
    # 1. DIM_DATE covering every Order Date and Ship Date
    all_dates = pd.Series(
        pd.concat([clean_df["Order Date"], clean_df["Ship Date"]]).dropna().unique()
    ).sort_values()
    dim_date = pd.DataFrame({"full_date": all_dates})
    dim_date["date_key"] = dim_date["full_date"].dt.strftime("%Y%m%d").astype(int)
    dim_date["year_num"] = dim_date["full_date"].dt.year
    dim_date["quarter_num"] = dim_date["full_date"].dt.quarter
    dim_date["quarter_label"] = dim_date["full_date"].dt.to_period("Q").astype(str)
    dim_date["month_num"] = dim_date["full_date"].dt.month
    dim_date["month_name"] = dim_date["full_date"].dt.strftime("%b")
    dim_date["year_month"] = dim_date["full_date"].dt.strftime("%Y-%m")
    dim_date["day_of_week"] = dim_date["full_date"].dt.strftime("%a")
    dim_date["is_weekend"] = dim_date["full_date"].dt.day_of_week.isin([5, 6]).astype(int)
    dim_date["full_date"] = dim_date["full_date"].dt.strftime("%Y-%m-%d")
    dim_date = dim_date[
        [
            "date_key",
            "full_date",
            "year_num",
            "quarter_num",
            "quarter_label",
            "month_num",
            "month_name",
            "year_month",
            "day_of_week",
            "is_weekend",
        ]
    ].reset_index(drop=True)

    # 2. DIM_CUSTOMER
    dim_customer = (
        clean_df[["Customer ID", "Customer Name", "Segment"]]
        .drop_duplicates()
        .sort_values(["Customer ID"])
        .reset_index(drop=True)
    )
    dim_customer.insert(0, "customer_key", np.arange(1, len(dim_customer) + 1))
    dim_customer.columns = ["customer_key", "customer_id", "customer_name", "segment"]

    # 3. DIM_PRODUCT (surrogate key on ID + Name + Category + Sub-Category avoids 32-SKU name collision)
    dim_product = (
        clean_df[["Product ID", "Product Name", "Category", "Sub-Category"]]
        .drop_duplicates()
        .sort_values(["Category", "Sub-Category", "Product ID", "Product Name"])
        .reset_index(drop=True)
    )
    dim_product.insert(0, "product_key", np.arange(1, len(dim_product) + 1))
    dim_product.columns = ["product_key", "product_id", "product_name", "category", "sub_category"]

    # 4. DIM_GEOGRAPHY (surrogate key avoids Postal Code multi-city collision)
    dim_geography = (
        clean_df[["Country", "Region", "State", "City", "Postal Code"]]
        .drop_duplicates()
        .sort_values(["Region", "State", "City", "Postal Code"])
        .reset_index(drop=True)
    )
    dim_geography.insert(0, "geo_key", np.arange(1, len(dim_geography) + 1))
    dim_geography.columns = ["geo_key", "country", "region", "state", "city", "postal_code"]

    # 5. DIM_SHIP_MODE
    dim_ship_mode = (
        clean_df[["Ship Mode", "Sales Channel", "SLA Window"]]
        .drop_duplicates()
        .sort_values(["Ship Mode"])
        .reset_index(drop=True)
    )
    dim_ship_mode.insert(0, "ship_mode_key", np.arange(1, len(dim_ship_mode) + 1))
    dim_ship_mode.columns = ["ship_mode_key", "ship_mode", "sales_channel", "sla_window"]

    # 6. FACT_SALES
    fact = clean_df.copy()
    fact["order_date_key"] = fact["Order Date"].dt.strftime("%Y%m%d").astype(int)
    fact["ship_date_key"] = fact["Ship Date"].dt.strftime("%Y%m%d").astype(int)

    fact = fact.merge(
        dim_customer[["customer_key", "customer_id"]],
        left_on="Customer ID",
        right_on="customer_id",
        how="left",
    )
    fact = fact.merge(
        dim_product,
        left_on=["Product ID", "Product Name", "Category", "Sub-Category"],
        right_on=["product_id", "product_name", "category", "sub_category"],
        how="left",
    )
    fact = fact.merge(
        dim_geography,
        left_on=["Country", "Region", "State", "City", "Postal Code"],
        right_on=["country", "region", "state", "city", "postal_code"],
        how="left",
    )
    fact = fact.merge(
        dim_ship_mode[["ship_mode_key", "ship_mode"]],
        left_on="Ship Mode",
        right_on="ship_mode",
        how="left",
    )

    fact_sales = pd.DataFrame(
        {
            "sales_key": np.arange(1, len(fact) + 1),
            "source_row_id": fact["Row ID"].astype(int),
            "order_id": fact["Order ID"],
            "order_date_key": fact["order_date_key"].astype(int),
            "ship_date_key": fact["ship_date_key"].astype(int),
            "customer_key": fact["customer_key"].astype(int),
            "product_key": fact["product_key"].astype(int),
            "geo_key": fact["geo_key"].astype(int),
            "ship_mode_key": fact["ship_mode_key"].astype(int),
            "sales": fact["Sales"].round(4),
            "quantity": fact["Quantity"].astype(int),
            "discount": fact["Discount"].round(4),
            "profit": fact["Profit"].round(4),
            "ship_days": fact["Ship Days"].astype(int),
            "is_loss_order": fact["Is Loss Order"].astype(int),
            "profit_margin_pct": fact["Profit Margin Pct"].round(4),
        }
    )

    if len(fact_sales) != len(clean_df):
        raise AssertionError("Star schema join fan-out detected in fact_sales!")
    if abs(fact_sales["sales"].sum() - clean_df["Sales"].sum()) > 1e-2:
        raise AssertionError("Fact sales total diverged from clean dataframe!")

    return {
        "dim_date": dim_date,
        "dim_customer": dim_customer,
        "dim_product": dim_product,
        "dim_geography": dim_geography,
        "dim_ship_mode": dim_ship_mode,
        "fact_sales": fact_sales,
    }


def export_processed_outputs(
    clean_df: pd.DataFrame,
    quarantine_df: pd.DataFrame,
    star_tables: dict[str, pd.DataFrame],
    audit: CleaningAudit,
    output_dir: Path = DATA_PROCESSED_DIR,
) -> dict[str, Path]:
    """Persist cleaned CSV, Star Schema dimension/fact CSVs, quarantine log, and audit JSON."""
    output_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}

    clean_out = clean_df.copy()
    clean_out["Order Date"] = clean_out["Order Date"].dt.strftime("%Y-%m-%d")
    clean_out["Ship Date"] = clean_out["Ship Date"].dt.strftime("%Y-%m-%d")
    clean_csv = output_dir / "clean_superstore_sales.csv"
    clean_out.to_csv(clean_csv, index=False)
    paths["clean_csv"] = clean_csv

    quarantine_csv = output_dir / "quarantine_rows.csv"
    quarantine_df.to_csv(quarantine_csv, index=False)
    paths["quarantine_csv"] = quarantine_csv

    for name, table_df in star_tables.items():
        p = output_dir / f"{name}.csv"
        table_df.to_csv(p, index=False)
        paths[name] = p

    audit_json = output_dir / "cleaning_audit.json"
    audit_json.write_text(json.dumps(asdict(audit), indent=2), encoding="utf-8")
    paths["cleaning_audit_json"] = audit_json
    return paths


def create_dirty_test_fixture(
    raw_csv_path: Path = RAW_CSV_PATH,
    fixture_path: Path = Path(__file__).resolve().parent.parent / "data" / "test_fixtures" / "dirty_retail_test_batch.csv",
) -> Path:
    """Create a deterministic dirty retail CSV covering every required QA test case."""
    base = pd.read_csv(raw_csv_path, encoding="latin1", dtype=str).head(100).copy()
    fixture_path.parent.mkdir(parents=True, exist_ok=True)

    # Valid rows with format normalization needs (should survive cleaning!)
    formatted_rows = base.iloc[[0, 1, 2]].copy()
    formatted_rows.iloc[0, formatted_rows.columns.get_loc("Sales")] = "$261.96"
    formatted_rows.iloc[0, formatted_rows.columns.get_loc("Order Date")] = "2017-11-08"
    formatted_rows.iloc[0, formatted_rows.columns.get_loc("Ship Date")] = "2017-11-11"
    formatted_rows.iloc[0, formatted_rows.columns.get_loc("Region")] = "  south  "
    formatted_rows.iloc[0, formatted_rows.columns.get_loc("Row ID")] = "99001"
    formatted_rows.iloc[0, formatted_rows.columns.get_loc("Order ID")] = "CA-2017-FMT001"

    formatted_rows.iloc[1, formatted_rows.columns.get_loc("Sales")] = " 731.94 "
    formatted_rows.iloc[1, formatted_rows.columns.get_loc("Order Date")] = "08-Nov-2017"
    formatted_rows.iloc[1, formatted_rows.columns.get_loc("Ship Date")] = "11-Nov-2017"
    formatted_rows.iloc[1, formatted_rows.columns.get_loc("Category")] = "furniture"
    formatted_rows.iloc[1, formatted_rows.columns.get_loc("Postal Code")] = "5401"
    formatted_rows.iloc[1, formatted_rows.columns.get_loc("Row ID")] = "99002"
    formatted_rows.iloc[1, formatted_rows.columns.get_loc("Order ID")] = "CA-2017-FMT002"

    # Missing postal code only -> should impute '00000' and retain valid revenue
    formatted_rows.iloc[2, formatted_rows.columns.get_loc("Postal Code")] = ""
    formatted_rows.iloc[2, formatted_rows.columns.get_loc("Row ID")] = "99003"
    formatted_rows.iloc[2, formatted_rows.columns.get_loc("Order ID")] = "CA-2017-ZIP003"

    # Valid negative profit row (heavy discount loss) -> should retain & flag
    loss_row = base.iloc[[14]].copy()
    loss_row.iloc[0, loss_row.columns.get_loc("Row ID")] = "99004"
    loss_row.iloc[0, loss_row.columns.get_loc("Order ID")] = "CA-2017-LOSS04"
    loss_row.iloc[0, loss_row.columns.get_loc("Discount")] = "0.70"
    loss_row.iloc[0, loss_row.columns.get_loc("Profit")] = "-145.50"

    # Defective rows (must all be quarantined!)
    bad_rows = base.iloc[0:10].copy()
    bad_rows.iloc[0, bad_rows.columns.get_loc("Order ID")] = ""
    bad_rows.iloc[1, bad_rows.columns.get_loc("Sales")] = ""
    bad_rows.iloc[2, bad_rows.columns.get_loc("Region")] = ""
    bad_rows.iloc[3, bad_rows.columns.get_loc("Row ID")] = "99101"
    bad_rows.iloc[3, bad_rows.columns.get_loc("Sales")] = "-450.00"
    bad_rows.iloc[4, bad_rows.columns.get_loc("Row ID")] = "99102"
    bad_rows.iloc[4, bad_rows.columns.get_loc("Sales")] = "(125.00)"
    bad_rows.iloc[5, bad_rows.columns.get_loc("Row ID")] = "99103"
    bad_rows.iloc[5, bad_rows.columns.get_loc("Quantity")] = "-2"
    bad_rows.iloc[6, bad_rows.columns.get_loc("Row ID")] = "99104"
    bad_rows.iloc[6, bad_rows.columns.get_loc("Order Date")] = "13/45/2017"
    bad_rows.iloc[7, bad_rows.columns.get_loc("Row ID")] = "99105"
    bad_rows.iloc[7, bad_rows.columns.get_loc("Sales")] = "N/A_ERR"
    bad_rows.iloc[8, bad_rows.columns.get_loc("Row ID")] = "99106"
    bad_rows.iloc[8, bad_rows.columns.get_loc("Order Date")] = "11/15/2017"
    bad_rows.iloc[8, bad_rows.columns.get_loc("Ship Date")] = "11/10/2017"
    bad_rows.iloc[9, bad_rows.columns.get_loc("Row ID")] = "99107"
    bad_rows.iloc[9, bad_rows.columns.get_loc("Region")] = "Atlantis"

    # Exact duplicate of row 0 + Business-key duplicate (new Row ID 99108)
    exact_dup = base.iloc[[0]].copy()
    biz_dup = base.iloc[[1]].copy()
    biz_dup.iloc[0, biz_dup.columns.get_loc("Row ID")] = "99108"

    dirty_df = pd.concat(
        [base, formatted_rows, loss_row, bad_rows, exact_dup, biz_dup],
        ignore_index=True,
    )
    dirty_df.to_csv(fixture_path, index=False)
    return fixture_path
