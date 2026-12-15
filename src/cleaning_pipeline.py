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
    DATA_PROCESSED_DIR,
    DELIVERY_SLA_DAYS,
    EXPECTED_RAW_COLUMNS,
    RAW_CSV_PATH,
    RECONCILIATION_TOLERANCE_PCT,
    REQUIRED_NON_NULL_COLUMNS,
    VALID_CATEGORIES,
    VALID_DELIVERY_MODES,
    VALID_GENDERS,
    VALID_REGIONS,
    VALID_SEGMENTS,
)

REGION_LOOKUP = {
    "west": "West",
    "w": "West",
    "east": "East",
    "e": "East",
    "south": "South",
    "sth": "South",
    "s": "South",
    "north": "North",
    "nort": "North",
    "n": "North",
}
GENDER_LOOKUP = {
    "male": "Male",
    "m": "Male",
    "female": "Female",
    "f": "Female",
}
CATEGORY_LOOKUP = {c.lower(): c for c in VALID_CATEGORIES}
SEGMENT_LOOKUP = {s.lower(): s for s in VALID_SEGMENTS}
DELIVERY_LOOKUP = {d.lower(): d for d in VALID_DELIVERY_MODES}

# Order is intentional: college CSV uses ISO, DD-Mon-YYYY, DD/MM/YYYY (slashes), MM-DD-YYYY (dashes)
DATE_FORMATS = (
    "%Y-%m-%d",
    "%d-%b-%Y",
    "%d/%m/%Y",
    "%m-%d-%Y",
    "%Y/%m/%d",
    "%m/%d/%Y",
    "%d-%m-%Y",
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
    invalid_region_or_gender_quarantined: int
    exact_row_duplicates_removed: int
    transaction_id_duplicates_removed: int
    total_quarantined_rows: int
    quarantined_sales_sum: float
    duplicate_quarantined_sales: float
    deduplicated_source_sales: float
    strings_standardized: int
    non_iso_order_dates_parsed: int
    non_iso_delivery_dates_parsed: int
    discounts_remediated: int
    delivery_dates_remediated: int
    age_outliers_or_nulls_remediated: int
    incomes_imputed: int
    ratings_or_satisfaction_imputed: int
    clean_row_count: int
    clean_total_sales: float
    clean_total_cost: float
    clean_total_profit: float
    clean_total_quantity: int
    distinct_transactions: int
    distinct_customers: int
    returned_orders_count: int
    sales_delta_vs_dedup_source: float
    sales_delta_pct_vs_dedup_source: float
    gross_accounting_residual: float
    within_tolerance: bool


def load_raw_csv(csv_path: Path | str = RAW_CSV_PATH) -> pd.DataFrame:
    """Load a raw retail CSV as strings first so messy dates/currency/casing stay inspectable."""
    path = Path(csv_path)
    last_err: Exception | None = None
    for enc in ("utf-8-sig", "utf-8", "latin1", "cp1252"):
        try:
            df = pd.read_csv(path, encoding=enc, dtype=str, keep_default_na=True)
            missing_cols = [c for c in EXPECTED_RAW_COLUMNS if c not in df.columns]
            if missing_cols:
                raise ValueError(f"Missing expected columns: {missing_cols}")
            return df
        except UnicodeDecodeError as exc:
            last_err = exc
    raise RuntimeError(f"Failed to read {path}: {last_err}")


def parse_currency_or_float(val: Any) -> float:
    """Normalize numeric/currency strings like '$1,249.99', '₹887.94', or '(450.00)' into float."""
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
    cleaned = re.sub(r"[₹\$,\s]", "", text)
    try:
        num = float(cleaned)
        return -abs(num) if negative else num
    except ValueError:
        return np.nan


def parse_flexible_date(series: pd.Series) -> tuple[pd.Series, int]:
    """Parse multi-format date strings cleanly and count non-ISO dates normalized."""
    cleaned = series.astype("string").str.strip()
    iso_parsed = pd.to_datetime(cleaned, format="%Y-%m-%d", errors="coerce")
    result = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    remaining = cleaned.notna() & (cleaned != "")
    for fmt in DATE_FORMATS:
        if not remaining.any():
            break
        parsed = pd.to_datetime(cleaned[remaining], format=fmt, errors="coerce")
        hit = parsed.notna()
        result.loc[parsed.index[hit]] = parsed[hit]
        remaining.loc[parsed.index[hit]] = False
    non_iso_fixed = int((result.notna() & iso_parsed.isna()).sum())
    return result, non_iso_fixed


def _canonicalize_column(
    series: pd.Series, lookup: dict[str, str]
) -> tuple[pd.Series, int]:
    """Trim whitespace and normalize case/typos via canonical domain mapping."""
    orig = series.astype("string")
    trimmed = orig.str.strip()
    mapped = trimmed.str.lower().map(lookup).fillna(trimmed)
    changed = int((orig.fillna("") != mapped.fillna("")).sum())
    return mapped, changed


def clean_sales_dataframe(
    raw_df: pd.DataFrame, source_name: str = "retail_customer_sales_dataset.csv"
) -> tuple[pd.DataFrame, pd.DataFrame, CleaningAudit]:
    """Clean raw retail records, quarantine defective/duplicate rows, and remediate field anomalies."""
    df = raw_df.copy()
    df["_source_row_num"] = np.arange(1, len(df) + 1)
    raw_row_count = len(df)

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

    # 1. Standardize strings, typos, and casing
    strings_standardized = 0
    for col in ("Transaction_ID", "Customer_ID", "State", "City", "Product", "Payment_Method", "Satisfaction_Level", "Returned"):
        orig = df[col].astype("string")
        trimmed = orig.str.strip()
        strings_standardized += int((orig.fillna("") != trimmed.fillna("")).sum())
        df[col] = trimmed

    for col, lookup in (
        ("Region", REGION_LOOKUP),
        ("Gender", GENDER_LOOKUP),
        ("Product_Category", CATEGORY_LOOKUP),
        ("Customer_Segment", SEGMENT_LOOKUP),
        ("Delivery_Mode", DELIVERY_LOOKUP),
    ):
        df[col], chg = _canonicalize_column(df[col], lookup)
        strings_standardized += chg

    df["Returned"] = df["Returned"].str.strip().str.capitalize()

    # Empty string to NaN in required columns
    for col in REQUIRED_NON_NULL_COLUMNS:
        empty_mask = df[col].astype("string").str.strip().isin(["", "nan", "None", "NULL"])
        df.loc[empty_mask, col] = np.nan

    # 2. Quarantine null required fields
    null_mask = df[REQUIRED_NON_NULL_COLUMNS].isna().any(axis=1)
    null_quarantined = _quarantine(null_mask, "NULL_REQUIRED_FIELD")

    # 3. Parse numeric & date columns and quarantine format errors
    df["_qty_num"] = df["Quantity"].apply(parse_currency_or_float)
    df["_price_num"] = df["Unit_Price"].apply(parse_currency_or_float)
    df["_disc_num"] = df["Discount"].apply(parse_currency_or_float)
    df["_sales_num"] = df["Sales"].apply(parse_currency_or_float)
    df["_cost_num"] = df["Cost"].apply(parse_currency_or_float)
    df["_profit_num"] = df["Profit"].apply(parse_currency_or_float)
    df["_age_num"] = df["Age"].apply(parse_currency_or_float)
    df["_income_num"] = df["Income"].apply(parse_currency_or_float)
    df["_rating_num"] = df["Customer_Rating"].apply(parse_currency_or_float)

    df["_order_dt"], non_iso_order_dates = parse_flexible_date(df["Order_Date"])
    deliv_non_null = df["Delivery_Date"].notna() & (df["Delivery_Date"].astype("string").str.strip() != "")
    df["_deliv_dt"], non_iso_deliv_dates = parse_flexible_date(df["Delivery_Date"])

    fmt_mask = (
        df["_qty_num"].isna()
        | df["_price_num"].isna()
        | df["_sales_num"].isna()
        | df["_cost_num"].isna()
        | df["_profit_num"].isna()
        | df["_order_dt"].isna()
        | (deliv_non_null & df["_deliv_dt"].isna())
        | (df["_qty_num"] % 1 != 0)
    )
    format_quarantined = _quarantine(fmt_mask, "DATA_FORMAT_OR_RANGE_ERROR")

    df["Quantity"] = df.pop("_qty_num").astype(int)
    df["Unit_Price"] = df.pop("_price_num").astype(float)
    df["Discount"] = df.pop("_disc_num").astype(float)
    df["Sales"] = df.pop("_sales_num").astype(float)
    df["Cost"] = df.pop("_cost_num").astype(float)
    df["Profit"] = df.pop("_profit_num").astype(float)
    df["Age"] = df.pop("_age_num").astype(float)
    df["Income"] = df.pop("_income_num").astype(float)
    df["Customer_Rating"] = df.pop("_rating_num").astype(float)
    df["Order_Date"] = df.pop("_order_dt")
    df["Delivery_Date"] = df.pop("_deliv_dt")

    # 4. Quarantine negative or zero Sales / Quantity / Unit_Price / Cost
    neg_mask = (df["Sales"] <= 0.0) | (df["Quantity"] <= 0) | (df["Unit_Price"] <= 0.0) | (df["Cost"] < 0.0)
    neg_quarantined = _quarantine(neg_mask, "NEGATIVE_OR_ZERO_SALES_OR_QTY")

    # 5. Quarantine unrecognized Region / Gender / Category
    bad_domain_mask = (
        (~df["Region"].isin(VALID_REGIONS))
        | (~df["Gender"].isin(VALID_GENDERS))
        | (~df["Product_Category"].isin(VALID_CATEGORIES))
    )
    domain_quarantined = _quarantine(bad_domain_mask, "INVALID_DOMAIN_VALUE")

    # 6. Exact duplicate removal (after canonicalizing date/region/gender) + remaining Transaction_ID duplicates
    biz_cols = [c for c in EXPECTED_RAW_COLUMNS if c in df.columns]
    exact_dup_mask = df.duplicated(subset=biz_cols, keep="first")
    exact_dups_removed = _quarantine(exact_dup_mask, "EXACT_DUPLICATE_ROW")

    txn_dup_mask = df.duplicated(subset=["Transaction_ID"], keep="first")
    txn_dups_removed = _quarantine(txn_dup_mask, "TRANSACTION_ID_DUPLICATE_ROW")

    # 7. Field-level remediation on surviving clean transactions (preserving 100% of valid Sales)
    # 7a. Discount recovery for missing or out-of-range [0, 1] values via Sales = Qty * Price * (1 - Disc)
    bad_disc_mask = df["Discount"].isna() | (df["Discount"] < 0.0) | (df["Discount"] > 1.0)
    discounts_remediated = int(bad_disc_mask.sum())
    if discounts_remediated > 0:
        recovered = 1.0 - (df.loc[bad_disc_mask, "Sales"] / (df.loc[bad_disc_mask, "Quantity"] * df.loc[bad_disc_mask, "Unit_Price"]))
        df.loc[bad_disc_mask, "Discount"] = recovered.clip(0.0, 0.95).round(2)

    # 7b. Delivery Date missing or Delivery_Date < Order_Date
    deliv_anom_mask = df["Delivery_Date"].isna() | (df["Delivery_Date"] < df["Order_Date"])
    delivery_dates_remediated = int(deliv_anom_mask.sum())
    df["Is_Delivery_Anomaly"] = deliv_anom_mask.astype(int)
    if delivery_dates_remediated > 0:
        sla_offsets = pd.to_timedelta(df.loc[deliv_anom_mask, "Delivery_Mode"].map(lambda m: DELIVERY_SLA_DAYS.get(m, 5)), unit="D")
        df.loc[deliv_anom_mask, "Delivery_Date"] = df.loc[deliv_anom_mask, "Order_Date"] + sla_offsets

    # 7c. Age (<18 or >100 -> median) & Income (missing -> segment median)
    bad_age_mask = df["Age"].isna() | (df["Age"] < 18.0) | (df["Age"] > 100.0)
    ages_remediated = int(bad_age_mask.sum())
    df.loc[bad_age_mask, "Age"] = np.nan
    valid_age_median = float(df["Age"].median()) if df["Age"].notna().any() else 35.0
    df["Age"] = df["Age"].fillna(df.groupby("Customer_Segment")["Age"].transform("median")).fillna(valid_age_median).round(0).astype(int)

    incomes_imputed = int(df["Income"].isna().sum())
    valid_inc_median = float(df["Income"].median()) if df["Income"].notna().any() else 50000.0
    df["Income"] = df["Income"].fillna(df.groupby("Customer_Segment")["Income"].transform("median")).fillna(valid_inc_median).round(2)

    # 7d. Customer_Rating & Satisfaction_Level imputation
    ratings_missing = df["Customer_Rating"].isna()
    sat_missing = df["Satisfaction_Level"].isna()
    ratings_or_sat_imputed = int((ratings_missing | sat_missing).sum())
    median_rating = float(df["Customer_Rating"].median()) if df["Customer_Rating"].notna().any() else 3.0
    df["Customer_Rating"] = df["Customer_Rating"].fillna(median_rating).round(1)
    inferred_sat = np.where(df["Customer_Rating"] >= 4.0, "High", np.where(df["Customer_Rating"] >= 3.0, "Medium", "Low"))
    df["Satisfaction_Level"] = df["Satisfaction_Level"].fillna(pd.Series(inferred_sat, index=df.index))

    # 8. Derived retail & e-commerce analytical fields
    df["Order_Year"] = df["Order_Date"].dt.year
    df["Order_Quarter"] = df["Order_Date"].dt.to_period("Q").astype(str)
    df["Order_Month_Num"] = df["Order_Date"].dt.month
    df["Order_YearMonth"] = df["Order_Date"].dt.strftime("%Y-%m")
    df["Delivery_Days"] = (df["Delivery_Date"] - df["Order_Date"]).dt.days.astype(int)
    df["Gross_Sales"] = (df["Quantity"] * df["Unit_Price"]).round(2)
    df["Discount_Amount"] = (df["Gross_Sales"] - df["Sales"]).round(2)
    df["Profit_Margin_Pct"] = np.where(df["Sales"] > 0, (df["Profit"] / df["Sales"]) * 100.0, 0.0).round(2)
    df["Is_Returned"] = (df["Returned"] == "Yes").astype(int)
    df["Is_Loss_Order"] = (df["Profit"] < 0).astype(int)
    df["Age_Band"] = pd.cut(
        df["Age"],
        bins=[0, 24, 34, 44, 54, 120],
        labels=["18-24", "25-34", "35-44", "45-54", "55+"],
    ).astype(str)
    df["Income_Tier"] = pd.cut(
        df["Income"],
        bins=[-1, 35000, 60000, 100000, 1e9],
        labels=["<35K", "35K-60K", "60K-100K", "100K+"],
    ).astype(str)

    clean_df = df.drop(columns=["_source_row_num"]).reset_index(drop=True)
    quarantine_df = (
        pd.concat(quarantine_parts, ignore_index=True)
        if quarantine_parts
        else pd.DataFrame(columns=[*EXPECTED_RAW_COLUMNS, "_source_row_num", "quarantine_reason"])
    )

    quarantined_sales_sum = (
        float(quarantine_df["Sales"].apply(parse_currency_or_float).dropna().sum())
        if len(quarantine_df)
        else 0.0
    )
    dup_mask_q = quarantine_df["quarantine_reason"].isin(["EXACT_DUPLICATE_ROW", "TRANSACTION_ID_DUPLICATE_ROW"]) if len(quarantine_df) else pd.Series(dtype=bool)
    duplicate_quarantined_sales = (
        float(quarantine_df.loc[dup_mask_q, "Sales"].apply(parse_currency_or_float).dropna().sum())
        if len(quarantine_df) and dup_mask_q.any()
        else 0.0
    )

    clean_total_sales = float(clean_df["Sales"].sum())
    dedup_source_sales = raw_parseable_total_sales - quarantined_sales_sum
    sales_delta = clean_total_sales - dedup_source_sales
    sales_delta_pct = (
        abs(sales_delta) / dedup_source_sales * 100.0 if dedup_source_sales > 0 else 0.0
    )
    gross_residual = abs((clean_total_sales + quarantined_sales_sum) - raw_parseable_total_sales)

    audit = CleaningAudit(
        source_file=source_name,
        raw_row_count=raw_row_count,
        raw_parseable_total_sales=round(raw_parseable_total_sales, 2),
        null_required_quarantined=null_quarantined,
        format_error_quarantined=format_quarantined,
        negative_or_zero_sales_quarantined=neg_quarantined,
        invalid_region_or_gender_quarantined=domain_quarantined,
        exact_row_duplicates_removed=exact_dups_removed,
        transaction_id_duplicates_removed=txn_dups_removed,
        total_quarantined_rows=len(quarantine_df),
        quarantined_sales_sum=round(quarantined_sales_sum, 2),
        duplicate_quarantined_sales=round(duplicate_quarantined_sales, 2),
        deduplicated_source_sales=round(dedup_source_sales, 2),
        strings_standardized=strings_standardized,
        non_iso_order_dates_parsed=non_iso_order_dates,
        non_iso_delivery_dates_parsed=non_iso_deliv_dates,
        discounts_remediated=discounts_remediated,
        delivery_dates_remediated=delivery_dates_remediated,
        age_outliers_or_nulls_remediated=ages_remediated,
        incomes_imputed=incomes_imputed,
        ratings_or_satisfaction_imputed=ratings_or_sat_imputed,
        clean_row_count=len(clean_df),
        clean_total_sales=round(clean_total_sales, 2),
        clean_total_cost=round(float(clean_df["Cost"].sum()), 2),
        clean_total_profit=round(float(clean_df["Profit"].sum()), 2),
        clean_total_quantity=int(clean_df["Quantity"].sum()),
        distinct_transactions=int(clean_df["Transaction_ID"].nunique()),
        distinct_customers=int(clean_df["Customer_ID"].nunique()),
        returned_orders_count=int(clean_df["Is_Returned"].sum()),
        sales_delta_vs_dedup_source=round(sales_delta, 4),
        sales_delta_pct_vs_dedup_source=round(sales_delta_pct, 6),
        gross_accounting_residual=round(gross_residual, 4),
        within_tolerance=bool(sales_delta_pct <= RECONCILIATION_TOLERANCE_PCT and gross_residual < 0.05),
    )
    return clean_df, quarantine_df, audit


def build_star_schema_tables(clean_df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Construct Kimball Star Schema dimension and fact DataFrames with surrogate keys."""
    # 1. DIM_DATE covering every Order_Date and Delivery_Date
    all_dates = pd.Series(
        pd.concat([clean_df["Order_Date"], clean_df["Delivery_Date"]]).dropna().unique()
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

    # 2. DIM_CUSTOMER (1:1 per Customer_ID using modal Gender & median Age/Income)
    cust_agg = (
        clean_df.sort_values(["Customer_ID", "Order_Date"])
        .groupby("Customer_ID", as_index=False)
        .agg(
            gender=("Gender", "first"),
            age=("Age", "median"),
            income=("Income", "median"),
        )
    )
    cust_agg["age"] = cust_agg["age"].round(0).astype(int)
    cust_agg["income"] = cust_agg["income"].round(2)
    cust_agg["age_band"] = pd.cut(
        cust_agg["age"], bins=[0, 24, 34, 44, 54, 120], labels=["18-24", "25-34", "35-44", "45-54", "55+"]
    ).astype(str)
    cust_agg["income_tier"] = pd.cut(
        cust_agg["income"], bins=[-1, 35000, 60000, 100000, 1e9], labels=["<35K", "35K-60K", "60K-100K", "100K+"]
    ).astype(str)
    cust_agg = cust_agg.rename(columns={"Customer_ID": "customer_id"})
    cust_agg.insert(0, "customer_key", np.arange(1, len(cust_agg) + 1))
    dim_customer = cust_agg[["customer_key", "customer_id", "gender", "age", "age_band", "income", "income_tier"]]

    # 3. DIM_PRODUCT
    dim_product = (
        clean_df[["Product", "Product_Category"]]
        .drop_duplicates()
        .sort_values(["Product_Category", "Product"])
        .reset_index(drop=True)
    )
    dim_product.insert(0, "product_key", np.arange(1, len(dim_product) + 1))
    dim_product.columns = ["product_key", "product_name", "product_category"]

    # 4. DIM_GEOGRAPHY
    dim_geography = (
        clean_df[["Region", "State", "City"]]
        .drop_duplicates()
        .sort_values(["Region", "State", "City"])
        .reset_index(drop=True)
    )
    dim_geography.insert(0, "geo_key", np.arange(1, len(dim_geography) + 1))
    dim_geography.columns = ["geo_key", "region", "state", "city"]

    # 5. DIM_CHANNEL_SEGMENT (prevents Customer_Segment fan-out across multi-segment Customer_IDs)
    dim_channel_segment = (
        clean_df[["Customer_Segment", "Payment_Method", "Delivery_Mode"]]
        .drop_duplicates()
        .sort_values(["Customer_Segment", "Payment_Method", "Delivery_Mode"])
        .reset_index(drop=True)
    )
    dim_channel_segment.insert(0, "channel_key", np.arange(1, len(dim_channel_segment) + 1))
    dim_channel_segment.columns = ["channel_key", "customer_segment", "payment_method", "delivery_mode"]

    # 6. FACT_SALES
    fact = clean_df.copy()
    fact["order_date_key"] = fact["Order_Date"].dt.strftime("%Y%m%d").astype(int)
    fact["delivery_date_key"] = fact["Delivery_Date"].dt.strftime("%Y%m%d").astype(int)

    fact = fact.merge(dim_customer[["customer_key", "customer_id"]], left_on="Customer_ID", right_on="customer_id", how="left")
    fact = fact.merge(dim_product, left_on=["Product", "Product_Category"], right_on=["product_name", "product_category"], how="left")
    fact = fact.merge(dim_geography, left_on=["Region", "State", "City"], right_on=["region", "state", "city"], how="left")
    fact = fact.merge(
        dim_channel_segment,
        left_on=["Customer_Segment", "Payment_Method", "Delivery_Mode"],
        right_on=["customer_segment", "payment_method", "delivery_mode"],
        how="left",
    )

    fact_sales = pd.DataFrame(
        {
            "sales_key": np.arange(1, len(fact) + 1),
            "transaction_id": fact["Transaction_ID"],
            "order_date_key": fact["order_date_key"].astype(int),
            "delivery_date_key": fact["delivery_date_key"].astype(int),
            "customer_key": fact["customer_key"].astype(int),
            "product_key": fact["product_key"].astype(int),
            "geo_key": fact["geo_key"].astype(int),
            "channel_key": fact["channel_key"].astype(int),
            "quantity": fact["Quantity"].astype(int),
            "unit_price": fact["Unit_Price"].round(2),
            "discount": fact["Discount"].round(2),
            "gross_sales": fact["Gross_Sales"].round(2),
            "discount_amount": fact["Discount_Amount"].round(2),
            "sales": fact["Sales"].round(2),
            "cost": fact["Cost"].round(2),
            "profit": fact["Profit"].round(2),
            "profit_margin_pct": fact["Profit_Margin_Pct"].round(2),
            "delivery_days": fact["Delivery_Days"].astype(int),
            "customer_rating": fact["Customer_Rating"].round(1),
            "satisfaction_level": fact["Satisfaction_Level"],
            "is_returned": fact["Is_Returned"].astype(int),
            "is_loss_order": fact["Is_Loss_Order"].astype(int),
            "is_delivery_anomaly": fact["Is_Delivery_Anomaly"].astype(int),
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
        "dim_channel_segment": dim_channel_segment,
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
    clean_out["Order_Date"] = clean_out["Order_Date"].dt.strftime("%Y-%m-%d")
    clean_out["Delivery_Date"] = clean_out["Delivery_Date"].dt.strftime("%Y-%m-%d")
    clean_csv = output_dir / "clean_retail_sales.csv"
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
    """Create a deterministic dirty retail CSV covering every required QA edge case."""
    base = pd.read_csv(raw_csv_path, encoding="utf-8-sig", dtype=str).head(100).copy()
    fixture_path.parent.mkdir(parents=True, exist_ok=True)

    # 3 valid messy-format rows that MUST survive cleaning after normalization/remediation
    fmt_rows = base.iloc[[0, 1, 2]].copy()
    fmt_rows.iloc[0, fmt_rows.columns.get_loc("Transaction_ID")] = "TXN999001"
    fmt_rows.iloc[0, fmt_rows.columns.get_loc("Sales")] = "₹1,811.40"
    fmt_rows.iloc[0, fmt_rows.columns.get_loc("Order_Date")] = "19-Dec-2023"
    fmt_rows.iloc[0, fmt_rows.columns.get_loc("Delivery_Date")] = "25-Dec-2023"
    fmt_rows.iloc[0, fmt_rows.columns.get_loc("Region")] = "  west  "
    fmt_rows.iloc[0, fmt_rows.columns.get_loc("Gender")] = "M"

    fmt_rows.iloc[1, fmt_rows.columns.get_loc("Transaction_ID")] = "TXN999002"
    fmt_rows.iloc[1, fmt_rows.columns.get_loc("Order_Date")] = "30/09/2023"
    fmt_rows.iloc[1, fmt_rows.columns.get_loc("Delivery_Date")] = "04/10/2023"
    fmt_rows.iloc[1, fmt_rows.columns.get_loc("Region")] = "Nort"
    fmt_rows.iloc[1, fmt_rows.columns.get_loc("Discount")] = ""  # recovered via arithmetic

    fmt_rows.iloc[2, fmt_rows.columns.get_loc("Transaction_ID")] = "TXN999003"
    fmt_rows.iloc[2, fmt_rows.columns.get_loc("Delivery_Date")] = "2023-01-05"  # < Order_Date -> remediated
    fmt_rows.iloc[2, fmt_rows.columns.get_loc("Age")] = "-9"  # out-of-range -> imputed

    # 9 corrupted rows that MUST be quarantined
    bad_rows = base.iloc[0:9].copy()
    bad_rows.iloc[0, bad_rows.columns.get_loc("Transaction_ID")] = ""  # null TXN ID
    bad_rows.iloc[1, bad_rows.columns.get_loc("Transaction_ID")] = "TXN999101"
    bad_rows.iloc[1, bad_rows.columns.get_loc("Sales")] = ""  # null Sales
    bad_rows.iloc[2, bad_rows.columns.get_loc("Transaction_ID")] = "TXN999102"
    bad_rows.iloc[2, bad_rows.columns.get_loc("Region")] = ""  # null Region
    bad_rows.iloc[3, bad_rows.columns.get_loc("Transaction_ID")] = "TXN999103"
    bad_rows.iloc[3, bad_rows.columns.get_loc("Sales")] = "-450.00"  # negative Sales
    bad_rows.iloc[4, bad_rows.columns.get_loc("Transaction_ID")] = "TXN999104"
    bad_rows.iloc[4, bad_rows.columns.get_loc("Sales")] = "(125.00)"  # accounting negative Sales
    bad_rows.iloc[5, bad_rows.columns.get_loc("Transaction_ID")] = "TXN999105"
    bad_rows.iloc[5, bad_rows.columns.get_loc("Quantity")] = "-2"  # negative Qty
    bad_rows.iloc[6, bad_rows.columns.get_loc("Transaction_ID")] = "TXN999106"
    bad_rows.iloc[6, bad_rows.columns.get_loc("Order_Date")] = "31-02-2024"  # impossible date
    bad_rows.iloc[7, bad_rows.columns.get_loc("Transaction_ID")] = "TXN999107"
    bad_rows.iloc[7, bad_rows.columns.get_loc("Sales")] = "BAD_NUM"  # format error
    bad_rows.iloc[8, bad_rows.columns.get_loc("Transaction_ID")] = "TXN999108"
    bad_rows.iloc[8, bad_rows.columns.get_loc("Region")] = "Atlantis"  # invalid region

    # 1 exact duplicate + 1 Transaction_ID duplicate with different formatting
    exact_dup = base.iloc[[0]].copy()
    fmt_dup = base.iloc[[1]].copy()
    fmt_dup.iloc[0, fmt_dup.columns.get_loc("Region")] = "Nort"

    dirty_df = pd.concat([base, fmt_rows, bad_rows, exact_dup, fmt_dup], ignore_index=True)
    dirty_df.to_csv(fixture_path, index=False)
    return fixture_path
