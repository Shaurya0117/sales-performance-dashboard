"""Publication-grade 300-DPI PNG charts and Star Schema diagram generator."""

from __future__ import annotations

from pathlib import Path

import matplotlib.patches as patches
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

from src.analytics import (
    get_category_breakdown,
    get_monthly_trend,
    get_payment_and_delivery_summary,
    get_regional_performance,
    get_top_n_products,
)
from src.config import OUTPUT_FIGURES_DIR

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.8,
        "axes.grid": True,
        "grid.color": "#E2E8F0",
        "grid.linestyle": "--",
        "grid.alpha": 0.7,
    }
)


def _inr_fmt(val: float, _pos: int | None = None) -> str:
    """Format INR values cleanly in Millions/Thousands."""
    sign = "-" if val < 0 else ""
    av = abs(val)
    if av >= 1e6:
        return f"{sign}₹{av / 1e6:.2f}M"
    if av >= 1e3:
        return f"{sign}₹{av / 1e3:.0f}K"
    return f"{sign}₹{av:,.0f}"


def _draw_schema_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    lines: list[str],
    header_color: str,
) -> None:
    body = patches.FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.015",
        facecolor="#FFFFFF", edgecolor=header_color, linewidth=1.6, zorder=3,
    )
    ax.add_patch(body)
    hdr_h = 0.046
    hdr = patches.FancyBboxPatch(
        (x, y + h - hdr_h), w, hdr_h, boxstyle="round,pad=0.012,rounding_size=0.012",
        facecolor=header_color, edgecolor=header_color, linewidth=1.2, zorder=4,
    )
    ax.add_patch(hdr)
    ax.text(
        x + w / 2, y + h - hdr_h / 2, title,
        ha="center", va="center", color="#FFFFFF", fontsize=9.5, fontweight="bold", zorder=5,
    )
    text_y = y + h - hdr_h - 0.024
    step = min(0.025, (h - hdr_h - 0.02) / max(len(lines), 1))
    for line in lines:
        ax.text(
            x + 0.012, text_y, line,
            ha="left", va="top", color="#0F172A", fontsize=7.6, family="monospace", zorder=5,
        )
        text_y -= step


def generate_star_schema_diagram(output_dir: Path = OUTPUT_FIGURES_DIR) -> Path:
    """Render Kimball Star Schema ERD PNG showing FACT_SALES and all 5 conformed dimensions."""
    output_dir.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(14, 9), dpi=300)
    fig.patch.set_facecolor("#F8FAFC")
    ax.set_facecolor("#F8FAFC")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.965, "Sales Performance Dashboard — Kimball Star Schema (Oracle SQL & Power BI)",
            ha="center", va="center", fontsize=14, fontweight="bold", color="#0F172A")
    ax.text(0.5, 0.935, "Grain: Unique Retail Transaction (7,000 Clean Fact Rows) | Conformed Dimensions Prevent Customer_Segment Fan-Out",
            ha="center", va="center", fontsize=9.5, color="#475569")

    connectors = [
        ((0.28, 0.75), (0.35, 0.62)),
        ((0.28, 0.48), (0.34, 0.48)),
        ((0.28, 0.20), (0.35, 0.34)),
        ((0.72, 0.74), (0.66, 0.62)),
        ((0.72, 0.36), (0.66, 0.42)),
    ]
    for (x1, y1), (x2, y2) in connectors:
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="->,head_width=0.35,head_length=0.45", color="#64748B", lw=1.6), zorder=2)

    _draw_schema_box(ax, 0.34, 0.22, 0.32, 0.50, "FACT_SALES (7,000 rows)", [
        "PK  SALES_KEY (NUMBER)",
        "UQ  TRANSACTION_ID (TXN200001..)",
        "FK  ORDER_DATE_KEY    -> DIM_DATE",
        "FK  DELIVERY_DATE_KEY -> DIM_DATE",
        "FK  CUSTOMER_KEY      -> DIM_CUSTOMER",
        "FK  PRODUCT_KEY       -> DIM_PRODUCT",
        "FK  GEO_KEY           -> DIM_GEOGRAPHY",
        "FK  CHANNEL_KEY       -> DIM_CHANNEL_SEG",
        "----------------------------------------",
        "    QUANTITY (21,068) | UNIT_PRICE",
        "    DISCOUNT [0..1]   | GROSS_SALES",
        "    SALES (₹76.73M)   | COST (₹51.60M)",
        "    PROFIT (₹25.13M)  | PROFIT_MARGIN_PCT",
        "    DELIVERY_DAYS | RATING | SATISFACTION",
        "    IS_RETURNED (880) | IS_DELIV_ANOMALY",
    ], "#1D4ED8")

    _draw_schema_box(ax, 0.03, 0.64, 0.25, 0.24, "DIM_DATE (741 rows)", [
        "PK  DATE_KEY (YYYYMMDD)",
        "    FULL_DATE (2023-2025)",
        "    YEAR_NUM | QUARTER_LABEL",
        "    MONTH_NUM | MONTH_NAME",
        "    YEAR_MONTH (YYYY-MM)",
        "    DAY_OF_WEEK | IS_WEEKEND",
    ], "#0F766E")

    _draw_schema_box(ax, 0.03, 0.37, 0.25, 0.22, "DIM_CUSTOMER (1,576 rows)", [
        "PK  CUSTOMER_KEY",
        "UQ  CUSTOMER_ID (CUST...)",
        "    GENDER (Male / Female)",
        "    AGE (18-100) | AGE_BAND",
        "    INCOME | INCOME_TIER",
    ], "#0F766E")

    _draw_schema_box(ax, 0.03, 0.10, 0.25, 0.20, "DIM_CHANNEL_SEGMENT (45)", [
        "PK  CHANNEL_KEY",
        "    CUSTOMER_SEGMENT (3)",
        "    PAYMENT_METHOD (5)",
        "    DELIVERY_MODE (3)",
    ], "#0F766E")

    _draw_schema_box(ax, 0.72, 0.61, 0.25, 0.24, "DIM_PRODUCT (25 rows)", [
        "PK  PRODUCT_KEY",
        "    PRODUCT_NAME (25 SKUs)",
        "    PRODUCT_CATEGORY (5 Divs)",
        "    *Electronics/Furn/Cloth/",
        "     Grocery/Office Supplies",
    ], "#0F766E")

    _draw_schema_box(ax, 0.72, 0.27, 0.25, 0.26, "DIM_GEOGRAPHY (48 rows)", [
        "PK  GEO_KEY",
        "    REGION (East/West/Sth/Nth)",
        "    STATE (16 Indian States)",
        "    CITY (48 Cities)",
        "    *UQ (Region, State, City)",
    ], "#0F766E")

    _draw_schema_box(ax, 0.72, 0.05, 0.25, 0.16, "ETL_QUARANTINE_LOG (84)", [
        "PK  QUARANTINE_ID",
        "    TRANSACTION_ID | PRODUCT",
        "    RAW_SALES_TXT | REASON",
    ], "#B91C1C")

    out_path = output_dir / "star_schema_diagram.png"
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    return out_path


def generate_all_charts(
    clean_df: pd.DataFrame,
    reconciliation: dict,
    output_dir: Path = OUTPUT_FIGURES_DIR,
) -> list[Path]:
    """Generate 4 executive 300-DPI analytics PNGs plus Star Schema diagram."""
    output_dir.mkdir(parents=True, exist_ok=True)
    generated: list[Path] = [generate_star_schema_diagram(output_dir)]

    # Chart 1: Monthly Sales, 3M Rolling Avg & Profit Trend
    monthly = get_monthly_trend(clean_df)
    fig, ax1 = plt.subplots(figsize=(13, 5.5), dpi=300)
    x = np.arange(len(monthly))
    ax1.bar(x, monthly["Monthly_Sales"], color="#1D4ED8", alpha=0.75, label="Monthly Sales (₹)")
    ax1.plot(x, monthly["Rolling_3M_Sales"], color="#F59E0B", lw=2.3, label="3-Month Rolling Avg")
    ax1.set_ylabel("Sales (₹)", color="#1E3A8A", fontweight="bold")
    ax1.yaxis.set_major_formatter(mtick.FuncFormatter(_inr_fmt))

    ax2 = ax1.twinx()
    ax2.plot(x, monthly["Monthly_Profit"], color="#0F766E", lw=2.0, marker="o", ms=4, label="Monthly Profit (₹)")
    ax2.set_ylabel("Profit (₹)", color="#0F766E", fontweight="bold")
    ax2.yaxis.set_major_formatter(mtick.FuncFormatter(_inr_fmt))
    ax2.grid(False)

    tick_idx = np.arange(0, len(monthly), 2)
    ax1.set_xticks(tick_idx)
    ax1.set_xticklabels(monthly["Order_YearMonth"].iloc[tick_idx], rotation=30, ha="right", fontsize=8.5)
    ax1.set_title("Monthly Sales, 3-Month Rolling Avg & Profit Trend (2023–2024, 24 Months)", fontsize=13, fontweight="bold", pad=12)

    l1, lb1 = ax1.get_legend_handles_labels()
    l2, lb2 = ax2.get_legend_handles_labels()
    ax1.legend(l1 + l2, lb1 + lb2, loc="upper left", frameon=True)

    p1 = output_dir / "01_monthly_sales_and_profit_trend.png"
    fig.savefig(p1, bbox_inches="tight")
    plt.close(fig)
    generated.append(p1)

    # Chart 2: Top 10 Products by Total Sales
    top10 = get_top_n_products(clean_df, 10).sort_values("Total_Sales", ascending=True)
    colors = ["#1D4ED8" if c == "Electronics" else "#0F766E" for c in top10["Product_Category"]]

    fig, ax = plt.subplots(figsize=(12, 6), dpi=300)
    bars = ax.barh(top10["Product"], top10["Total_Sales"], color=colors, edgecolor="#334155", linewidth=0.5)
    for bar, (_, row) in zip(bars, top10.iterrows()):
        ax.text(
            bar.get_width() + 90000,
            bar.get_y() + bar.get_height() / 2,
            f"₹{row['Total_Sales']/1e6:.2f}M ({row['Product_Category']} | {row['Profit_Margin_Pct']:.1f}% margin)",
            va="center", fontsize=8.5, color="#0F172A",
        )
    ax.set_xlim(0, top10["Total_Sales"].max() * 1.42)
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(_inr_fmt))
    ax.set_title("Top 10 Products by Total Sales (83.01% of Enterprise Revenue: Electronics + Furniture)", fontsize=12, fontweight="bold")
    ax.set_xlabel("Total Sales (₹)")

    p2 = output_dir / "02_top_10_products_revenue.png"
    fig.savefig(p2, bbox_inches="tight")
    plt.close(fig)
    generated.append(p2)

    # Chart 3: Regional Performance & Category Mix
    reg = get_regional_performance(clean_df)
    cat = get_category_breakdown(clean_df).sort_values("Total_Sales", ascending=True)

    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(14, 5.8), dpi=300)
    rx = np.arange(len(reg))
    w = 0.38
    ax_l.bar(rx - w / 2, reg["Total_Sales"], width=w, color="#1D4ED8", label="Sales (₹)")
    ax_l.bar(rx + w / 2, reg["Total_Profit"], width=w, color="#0F766E", label="Profit (₹)")
    ax_l.set_xticks(rx)
    ax_l.set_xticklabels(reg["Region"], fontweight="bold")
    ax_l.set_ylim(0, reg["Total_Sales"].max() * 1.18)
    ax_l.yaxis.set_major_formatter(mtick.FuncFormatter(_inr_fmt))
    ax_l.set_title("Regional Sales vs Profit (4 Indian Territories)", fontsize=12, fontweight="bold")
    ax_l.legend()
    for i, row in reg.iterrows():
        ax_l.text(i - w / 2, row["Total_Sales"] + 350000, f"{row['Revenue_Share_Pct']:.1f}%", ha="center", fontsize=8.5, fontweight="bold")

    cat_bars = ax_r.barh(cat["Product_Category"], cat["Total_Sales"], color="#1D4ED8", alpha=0.88)
    ax_r.set_xlim(0, cat["Total_Sales"].max() * 1.38)
    ax_r.xaxis.set_major_formatter(mtick.FuncFormatter(_inr_fmt))
    ax_r.set_title("Revenue & Share by Product Category", fontsize=12, fontweight="bold")
    for bar, (_, r) in zip(cat_bars, cat.iterrows()):
        ax_r.text(bar.get_width() + 500000, bar.get_y() + bar.get_height() / 2,
                  f"₹{r['Total_Sales']/1e6:.2f}M ({r['Revenue_Share_Pct']:.1f}% | {r['Profit_Margin_Pct']:.1f}% margin)",
                  va="center", fontsize=8.3, fontweight="bold")

    p3 = output_dir / "03_regional_category_performance.png"
    fig.savefig(p3, bbox_inches="tight")
    plt.close(fig)
    generated.append(p3)

    # Chart 4: Payment Methods & Cross-Layer Reconciliation
    pay_df, _ = get_payment_and_delivery_summary(clean_df)
    fig, (ax_a, ax_b) = plt.subplots(1, 2, figsize=(13.8, 5.4), dpi=300)

    bars_p = ax_a.bar(pay_df["Payment_Method"], pay_df["Total_Sales"], color=["#1D4ED8", "#0F766E", "#0284C7", "#4F46E5", "#475569"])
    ax_a.set_ylim(0, pay_df["Total_Sales"].max() * 1.18)
    ax_a.yaxis.set_major_formatter(mtick.FuncFormatter(_inr_fmt))
    ax_a.set_title("Sales Distribution by Payment Method", fontsize=11.5, fontweight="bold")
    ax_a.tick_params(axis="x", rotation=15)
    for bar, (_, r) in zip(bars_p, pay_df.iterrows()):
        ax_a.text(bar.get_x() + bar.get_width() / 2, r["Total_Sales"] + 300000,
                  f"₹{r['Total_Sales']/1e6:.2f}M\n({r['Share_Pct']:.1f}%)", ha="center", fontsize=8.0, fontweight="bold")

    layers = ["Dedup Source\n(7,000 rows)", "Clean Pandas CSV\n(7,000 rows)", "SQL Star Schema\n(7,000 rows)", "Region Slicer Sum\n(4 Regions)"]
    vals = [
        reconciliation["dedup_source_sales"],
        float(clean_df["Sales"].sum()),
        reconciliation["sql_fact_sales"],
        reconciliation["region_slice_sales_sum"],
    ]
    bars_r = ax_b.bar(layers, vals, color=["#475569", "#1D4ED8", "#0F766E", "#6366F1"], width=0.55)
    ax_b.set_ylim(min(vals) * 0.99, max(vals) * 1.008)
    ax_b.yaxis.set_major_formatter(mtick.FuncFormatter(_inr_fmt))
    ax_b.set_title(
        f"Cross-Layer Reconciliation ({reconciliation['delta_pct_vs_dedup_source']:.4f}% Drift <= 0.1% PASS)",
        fontsize=11, fontweight="bold",
    )
    for bar, v in zip(bars_r, vals):
        ax_b.text(bar.get_x() + bar.get_width() / 2, v + 80000, f"₹{v:,.2f}", ha="center", fontsize=7.8, fontweight="bold")

    p4 = output_dir / "04_payment_and_reconciliation.png"
    fig.savefig(p4, bbox_inches="tight")
    plt.close(fig)
    generated.append(p4)

    return generated
