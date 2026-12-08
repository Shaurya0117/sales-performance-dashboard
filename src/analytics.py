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
            "total_profit": 0.0,
            "profit_margin_pct": 0.0,
            "total_orders": 0,
            "line_items": 0,
            "avg_order_value": 0.0,
            "total_units_sold": 0,
            "loss_order_lines": 0,
            "loss_order_pct": 0.0,
            "yoy_sales_growth_pct": None,
        }

    total_sales = float(df["Sales"].sum())
    total_profit = float(df["Profit"].sum())
    total_orders = int(df["Order ID"].nunique())
    line_items = int(len(df))
    total_units = int(df["Quantity"].sum())
    loss_lines = int((df["Profit"] < 0).sum())

    yearly = df.groupby("Order Year")["Sales"].sum().sort_index()
    yoy_growth = None
    if len(yearly) >= 2 and yearly.iloc[-2] > 0:
        yoy_growth = round(float((yearly.iloc[-1] - yearly.iloc[-2]) / yearly.iloc[-2] * 100.0), 2)

    return {
        "total_sales": round(total_sales, 2),
        "total_profit": round(total_profit, 2),
        "profit_margin_pct": round((total_profit / total_sales * 100.0) if total_sales else 0.0, 2),
        "total_orders": total_orders,
        "line_items": line_items,
        "avg_order_value": round((total_sales / total_orders) if total_orders else 0.0, 2),
        "total_units_sold": total_units,
        "loss_order_lines": loss_lines,
        "loss_order_pct": round((loss_lines / line_items * 100.0) if line_items else 0.0, 2),
        "yoy_sales_growth_pct": yoy_growth,
    }


def get_top_n_products(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Return Top N products by Total Sales with Category, Sub-Category, Profit & Margin %."""
    agg = (
        df.groupby(["Product Name", "Category", "Sub-Category"], as_index=False)
        .agg(
            Total_Sales=("Sales", "sum"),
            Total_Profit=("Profit", "sum"),
            Units_Sold=("Quantity", "sum"),
            Orders=("Order ID", "nunique"),
        )
        .sort_values("Total_Sales", ascending=False)
        .head(n)
        .reset_index(drop=True)
    )
    agg.insert(0, "Rank", np.arange(1, len(agg) + 1))
    agg["Profit_Margin_Pct"] = np.where(
        agg["Total_Sales"] > 0, (agg["Total_Profit"] / agg["Total_Sales"]) * 100.0, 0.0
    ).round(2)
    agg["Total_Sales"] = agg["Total_Sales"].round(2)
    agg["Total_Profit"] = agg["Total_Profit"].round(2)
    return agg


def get_monthly_trend(df: pd.DataFrame) -> pd.DataFrame:
    """Compute monthly sales, profit, MoM growth %, running YTD sales, and 3-month rolling average."""
    monthly = (
        df.groupby(["Order Year", "Order Month Num", "Order YearMonth"], as_index=False)
        .agg(
            Orders=("Order ID", "nunique"),
            Monthly_Sales=("Sales", "sum"),
            Monthly_Profit=("Profit", "sum"),
            Units=("Quantity", "sum"),
        )
        .sort_values("Order YearMonth")
        .reset_index(drop=True)
    )
    monthly["Profit_Margin_Pct"] = np.where(
        monthly["Monthly_Sales"] > 0,
        (monthly["Monthly_Profit"] / monthly["Monthly_Sales"]) * 100.0,
        0.0,
    ).round(2)
    monthly["Running_YTD_Sales"] = monthly.groupby("Order Year")["Monthly_Sales"].cumsum().round(2)
    monthly["MoM_Growth_Pct"] = (monthly["Monthly_Sales"].pct_change() * 100.0).round(2)
    monthly["Rolling_3M_Sales"] = monthly["Monthly_Sales"].rolling(3, min_periods=1).mean().round(2)
    monthly["Monthly_Sales"] = monthly["Monthly_Sales"].round(2)
    monthly["Monthly_Profit"] = monthly["Monthly_Profit"].round(2)
    return monthly


def get_regional_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate sales, profit, margin %, and share % by Region."""
    reg = (
        df.groupby("Region", as_index=False)
        .agg(
            Line_Items=("Order ID", "count"),
            Orders=("Order ID", "nunique"),
            Total_Sales=("Sales", "sum"),
            Total_Profit=("Profit", "sum"),
            Units=("Quantity", "sum"),
            Loss_Lines=("Is Loss Order", "sum"),
        )
        .sort_values("Total_Sales", ascending=False)
        .reset_index(drop=True)
    )
    total = reg["Total_Sales"].sum()
    reg["Revenue_Share_Pct"] = np.where(total > 0, reg["Total_Sales"] / total * 100.0, 0.0).round(2)
    reg["Profit_Margin_Pct"] = np.where(
        reg["Total_Sales"] > 0, reg["Total_Profit"] / reg["Total_Sales"] * 100.0, 0.0
    ).round(2)
    reg["Total_Sales"] = reg["Total_Sales"].round(2)
    reg["Total_Profit"] = reg["Total_Profit"].round(2)
    return reg


def get_category_and_subcategory_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Compute Category -> Sub-Category drill-down metrics."""
    sub = (
        df.groupby(["Category", "Sub-Category"], as_index=False)
        .agg(
            Orders=("Order ID", "nunique"),
            Total_Sales=("Sales", "sum"),
            Total_Profit=("Profit", "sum"),
            Avg_Discount_Pct=("Discount", lambda s: s.mean() * 100.0),
            Loss_Lines=("Is Loss Order", "sum"),
            Line_Items=("Order ID", "count"),
        )
        .sort_values(["Category", "Total_Sales"], ascending=[True, False])
        .reset_index(drop=True)
    )
    sub["Profit_Margin_Pct"] = np.where(
        sub["Total_Sales"] > 0, sub["Total_Profit"] / sub["Total_Sales"] * 100.0, 0.0
    ).round(2)
    sub["Total_Sales"] = sub["Total_Sales"].round(2)
    sub["Total_Profit"] = sub["Total_Profit"].round(2)
    sub["Avg_Discount_Pct"] = sub["Avg_Discount_Pct"].round(2)
    return sub


def get_pareto_analysis(df: pd.DataFrame) -> dict[str, Any]:
    """Compute 80/20 Pareto product concentration summary."""
    prod = (
        df.groupby("Product Name", as_index=False)["Sales"]
        .sum()
        .sort_values("Sales", ascending=False)
        .reset_index(drop=True)
    )
    total_sales = float(prod["Sales"].sum())
    prod["Cum_Sales"] = prod["Sales"].cumsum()
    prod["Cum_Pct"] = np.where(total_sales > 0, prod["Cum_Sales"] / total_sales * 100.0, 0.0)
    top_80_count = int((prod["Cum_Pct"] <= 80.0).sum()) + (1 if len(prod) > 0 else 0)
    top_80_count = min(top_80_count, len(prod))
    top_20_pct_products = max(1, int(np.ceil(0.20 * len(prod))))
    rev_from_top_20_pct = float(prod.head(top_20_pct_products)["Sales"].sum() / total_sales * 100.0) if total_sales else 0.0
    return {
        "total_distinct_products": int(len(prod)),
        "products_for_80_pct_revenue": top_80_count,
        "pct_of_catalog_for_80_pct_revenue": round(top_80_count / len(prod) * 100.0, 2) if len(prod) else 0.0,
        "top_20_pct_catalog_revenue_share": round(rev_from_top_20_pct, 2),
    }


def get_discount_band_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Group orders into discount bands to quantify margin erosion."""
    bins = [-0.001, 0.0, 0.20, 0.40, 1.0]
    labels = ["0% (Full Price)", "1% - 20% (Standard)", "21% - 40% (Promo)", "> 40% (Clearance)"]
    temp = df.copy()
    temp["Discount_Band"] = pd.cut(temp["Discount"], bins=bins, labels=labels)
    res = (
        temp.groupby("Discount_Band", observed=False, as_index=False)
        .agg(
            Line_Items=("Order ID", "count"),
            Total_Sales=("Sales", "sum"),
            Total_Profit=("Profit", "sum"),
            Loss_Lines=("Is Loss Order", "sum"),
        )
    )
    res["Profit_Margin_Pct"] = np.where(
        res["Total_Sales"] > 0, res["Total_Profit"] / res["Total_Sales"] * 100.0, 0.0
    ).round(2)
    res["Loss_Rate_Pct"] = np.where(
        res["Line_Items"] > 0, res["Loss_Lines"] / res["Line_Items"] * 100.0, 0.0
    ).round(2)
    res["Total_Sales"] = res["Total_Sales"].round(2)
    res["Total_Profit"] = res["Total_Profit"].round(2)
    return res
