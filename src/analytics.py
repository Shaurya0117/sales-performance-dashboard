"""Core KPI, Top 10, Monthly Trend, Regional Drill-Down, and Pareto Analytics."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def compute_kpis(df: pd.DataFrame) -> dict[str, Any]:
    """Compute executive retail & e-commerce KPIs from a cleaned/sliced DataFrame."""
    if df.empty:
        return {
            "total_sales": 0.0,
            "total_gross_sales": 0.0,
            "total_cost": 0.0,
            "total_profit": 0.0,
            "profit_margin_pct": 0.0,
            "total_orders": 0,
            "avg_order_value": 0.0,
            "total_units_sold": 0,
            "returned_orders": 0,
            "return_rate_pct": 0.0,
            "yoy_sales_growth_pct": None,
        }

    total_sales = float(df["Sales"].sum())
    total_gross = float(df["Gross_Sales"].sum())
    total_cost = float(df["Cost"].sum())
    total_profit = float(df["Profit"].sum())
    total_orders = int(df["Transaction_ID"].nunique())
    total_units = int(df["Quantity"].sum())
    returned = int(df["Is_Returned"].sum())

    yearly = df.groupby("Order_Year")["Sales"].sum().sort_index()
    yoy_growth = None
    if len(yearly) >= 2 and yearly.iloc[-2] > 0:
        yoy_growth = round(float((yearly.iloc[-1] - yearly.iloc[-2]) / yearly.iloc[-2] * 100.0), 2)

    return {
        "total_sales": round(total_sales, 2),
        "total_gross_sales": round(total_gross, 2),
        "total_cost": round(total_cost, 2),
        "total_profit": round(total_profit, 2),
        "profit_margin_pct": round((total_profit / total_sales * 100.0) if total_sales else 0.0, 2),
        "total_orders": total_orders,
        "avg_order_value": round((total_sales / total_orders) if total_orders else 0.0, 2),
        "total_units_sold": total_units,
        "returned_orders": returned,
        "return_rate_pct": round((returned / len(df) * 100.0) if len(df) else 0.0, 2),
        "yoy_sales_growth_pct": yoy_growth,
    }


def get_top_n_products(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Return Top N products by Total Sales with Category, Units, Profit & Margin %."""
    agg = (
        df.groupby(["Product", "Product_Category"], as_index=False)
        .agg(
            Total_Sales=("Sales", "sum"),
            Total_Profit=("Profit", "sum"),
            Units_Sold=("Quantity", "sum"),
            Orders=("Transaction_ID", "nunique"),
            Return_Rate_Pct=("Is_Returned", lambda s: s.mean() * 100.0),
        )
        .sort_values("Total_Sales", ascending=False)
        .head(n)
        .reset_index(drop=True)
    )
    agg.insert(0, "Rank", np.arange(1, len(agg) + 1))
    agg["Profit_Margin_Pct"] = np.where(
        agg["Total_Sales"] > 0, (agg["Total_Profit"] / agg["Total_Sales"]) * 100.0, 0.0
    ).round(2)
    agg["Return_Rate_Pct"] = agg["Return_Rate_Pct"].round(2)
    agg["Total_Sales"] = agg["Total_Sales"].round(2)
    agg["Total_Profit"] = agg["Total_Profit"].round(2)
    return agg


def get_monthly_trend(df: pd.DataFrame) -> pd.DataFrame:
    """Compute monthly sales, profit, MoM growth %, running YTD sales, and 3-month rolling avg."""
    monthly = (
        df.groupby(["Order_Year", "Order_Month_Num", "Order_YearMonth"], as_index=False)
        .agg(
            Orders=("Transaction_ID", "nunique"),
            Monthly_Sales=("Sales", "sum"),
            Monthly_Profit=("Profit", "sum"),
            Units=("Quantity", "sum"),
        )
        .sort_values("Order_YearMonth")
        .reset_index(drop=True)
    )
    monthly["Profit_Margin_Pct"] = np.where(
        monthly["Monthly_Sales"] > 0,
        (monthly["Monthly_Profit"] / monthly["Monthly_Sales"]) * 100.0,
        0.0,
    ).round(2)
    monthly["Running_YTD_Sales"] = monthly.groupby("Order_Year")["Monthly_Sales"].cumsum().round(2)
    monthly["MoM_Growth_Pct"] = (monthly["Monthly_Sales"].pct_change() * 100.0).round(2)
    monthly["Rolling_3M_Sales"] = monthly["Monthly_Sales"].rolling(3, min_periods=1).mean().round(2)
    monthly["Monthly_Sales"] = monthly["Monthly_Sales"].round(2)
    monthly["Monthly_Profit"] = monthly["Monthly_Profit"].round(2)
    return monthly


def get_regional_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate sales, profit, margin %, return rate, and share % by Region."""
    reg = (
        df.groupby("Region", as_index=False)
        .agg(
            Orders=("Transaction_ID", "nunique"),
            Total_Sales=("Sales", "sum"),
            Total_Profit=("Profit", "sum"),
            Units=("Quantity", "sum"),
            Returned_Orders=("Is_Returned", "sum"),
        )
        .sort_values("Total_Sales", ascending=False)
        .reset_index(drop=True)
    )
    total = reg["Total_Sales"].sum()
    reg["Revenue_Share_Pct"] = np.where(total > 0, reg["Total_Sales"] / total * 100.0, 0.0).round(2)
    reg["Profit_Margin_Pct"] = np.where(
        reg["Total_Sales"] > 0, reg["Total_Profit"] / reg["Total_Sales"] * 100.0, 0.0
    ).round(2)
    reg["Return_Rate_Pct"] = np.where(
        reg["Orders"] > 0, reg["Returned_Orders"] / reg["Orders"] * 100.0, 0.0
    ).round(2)
    reg["Total_Sales"] = reg["Total_Sales"].round(2)
    reg["Total_Profit"] = reg["Total_Profit"].round(2)
    return reg


def get_category_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Compute Product Category breakdown metrics."""
    cat = (
        df.groupby("Product_Category", as_index=False)
        .agg(
            Orders=("Transaction_ID", "nunique"),
            Units=("Quantity", "sum"),
            Total_Sales=("Sales", "sum"),
            Total_Profit=("Profit", "sum"),
            Avg_Discount_Pct=("Discount", lambda s: s.mean() * 100.0),
            Returned_Orders=("Is_Returned", "sum"),
        )
        .sort_values("Total_Sales", ascending=False)
        .reset_index(drop=True)
    )
    total = cat["Total_Sales"].sum()
    cat["Revenue_Share_Pct"] = np.where(total > 0, cat["Total_Sales"] / total * 100.0, 0.0).round(2)
    cat["Profit_Margin_Pct"] = np.where(
        cat["Total_Sales"] > 0, cat["Total_Profit"] / cat["Total_Sales"] * 100.0, 0.0
    ).round(2)
    cat["Return_Rate_Pct"] = np.where(
        cat["Orders"] > 0, cat["Returned_Orders"] / cat["Orders"] * 100.0, 0.0
    ).round(2)
    cat["Total_Sales"] = cat["Total_Sales"].round(2)
    cat["Total_Profit"] = cat["Total_Profit"].round(2)
    cat["Avg_Discount_Pct"] = cat["Avg_Discount_Pct"].round(2)
    return cat


def get_pareto_analysis(df: pd.DataFrame) -> dict[str, Any]:
    """Compute 80/20 Pareto product concentration summary."""
    prod = (
        df.groupby("Product", as_index=False)["Sales"]
        .sum()
        .sort_values("Sales", ascending=False)
        .reset_index(drop=True)
    )
    total_sales = float(prod["Sales"].sum())
    prod["Cum_Sales"] = prod["Sales"].cumsum()
    prod["Cum_Pct"] = np.where(total_sales > 0, prod["Cum_Sales"] / total_sales * 100.0, 0.0)
    top_80_count = int((prod["Cum_Pct"] <= 80.0).sum()) + (1 if len(prod) > 0 else 0)
    top_80_count = min(top_80_count, len(prod))
    top_10_share = float(prod.head(10)["Sales"].sum() / total_sales * 100.0) if total_sales else 0.0
    return {
        "total_distinct_products": int(len(prod)),
        "products_for_80_pct_revenue": top_80_count,
        "pct_of_catalog_for_80_pct_revenue": round(top_80_count / len(prod) * 100.0, 2) if len(prod) else 0.0,
        "top_10_products_revenue_share": round(top_10_share, 2),
    }


def get_payment_and_delivery_summary(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Summarize performance across Payment Methods and Delivery Modes."""
    pay = (
        df.groupby("Payment_Method", as_index=False)
        .agg(Orders=("Transaction_ID", "nunique"), Total_Sales=("Sales", "sum"), Total_Profit=("Profit", "sum"))
        .sort_values("Total_Sales", ascending=False)
    )
    pay["Share_Pct"] = (pay["Total_Sales"] / df["Sales"].sum() * 100.0).round(2)
    pay["Total_Sales"] = pay["Total_Sales"].round(2)
    pay["Total_Profit"] = pay["Total_Profit"].round(2)

    deliv = (
        df.groupby("Delivery_Mode", as_index=False)
        .agg(
            Orders=("Transaction_ID", "nunique"),
            Avg_Delivery_Days=("Delivery_Days", "mean"),
            Total_Sales=("Sales", "sum"),
            Return_Rate_Pct=("Is_Returned", lambda s: s.mean() * 100.0),
        )
        .sort_values("Total_Sales", ascending=False)
    )
    deliv["Avg_Delivery_Days"] = deliv["Avg_Delivery_Days"].round(2)
    deliv["Return_Rate_Pct"] = deliv["Return_Rate_Pct"].round(2)
    deliv["Total_Sales"] = deliv["Total_Sales"].round(2)
    return pay, deliv
