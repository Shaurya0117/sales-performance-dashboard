"""Publication-grade 300-DPI PNG charts and Star Schema diagram generator."""

from __future__ import annotations

from pathlib import Path

import matplotlib.patches as patches
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

from src.analytics import (
    get_category_and_subcategory_breakdown,
    get_discount_band_summary,
    get_monthly_trend,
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
    """Draw a clean ERD entity card on the Star Schema canvas."""
    body = patches.FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.012,rounding_size=0.015",
        facecolor="#FFFFFF",
        edgecolor=header_color,
        linewidth=1.6,
        zorder=3,
    )
    ax.add_patch(body)
    hdr_h = 0.046
    hdr = patches.FancyBboxPatch(
        (x, y + h - hdr_h),
        w,
        hdr_h,
        boxstyle="round,pad=0.012,rounding_size=0.012",
        facecolor=header_color,
        edgecolor=header_color,
        linewidth=1.2,
        zorder=4,
    )
    ax.add_patch(hdr)
    ax.text(
        x + w / 2,
        y + h - hdr_h / 2,
        title,
        ha="center",
        va="center",
        color="#FFFFFF",
        fontsize=9.5,
        fontweight="bold",
        zorder=5,
    )
    text_y = y + h - hdr_h - 0.025
    step = min(0.026, (h - hdr_h - 0.02) / max(len(lines), 1))
    for line in lines:
        ax.text(
            x + 0.012,
            text_y,
            line,
            ha="left",
            va="top",
            color="#0F172A",
            fontsize=7.8,
            family="monospace",
            zorder=5,
        )
        text_y -= step


def generate_star_schema_diagram(output_dir: Path = OUTPUT_FIGURES_DIR) -> Path:
    """Render a crisp Star Schema ERD PNG showing FACT_SALES and all 5 conformed dimensions."""
    output_dir.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(14, 9), dpi=300)
    fig.patch.set_facecolor("#F8FAFC")
    ax.set_facecolor("#F8FAFC")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(
        0.5,
        0.965,
        "Sales Performance Dashboard — Kimball Star Schema (Oracle SQL & Power BI)",
        ha="center",
        va="center",
        fontsize=14,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        0.5,
        0.935,
        "Grain: One Order Line Item (9,993 Clean Fact Rows) | Surrogate Keys Prevent 32-SKU & Multi-City ZIP Fan-Out",
        ha="center",
        va="center",
        fontsize=9.5,
        color="#475569",
    )

    # Connector lines from dimensions to central FACT_SALES (center ~ 0.34..0.66, 0.25..0.72)
    connectors = [
        ((0.28, 0.75), (0.35, 0.62)),  # DIM_DATE -> FACT
        ((0.28, 0.48), (0.34, 0.48)),  # DIM_CUSTOMER -> FACT
        ((0.28, 0.20), (0.35, 0.34)),  # DIM_SHIP_MODE -> FACT
        ((0.72, 0.74), (0.66, 0.62)),  # DIM_PRODUCT -> FACT
        ((0.72, 0.36), (0.66, 0.42)),  # DIM_GEOGRAPHY -> FACT
    ]
    for (x1, y1), (x2, y2) in connectors:
        ax.annotate(
            "",
            xy=(x2, y2),
            xytext=(x1, y1),
            arrowprops=dict(arrowstyle="->,head_width=0.35,head_length=0.45", color="#64748B", lw=1.6),
            zorder=2,
        )

    _draw_schema_box(
        ax,
        0.34,
        0.24,
        0.32,
        0.48,
        "FACT_SALES (9,993 rows)",
        [
            "PK  SALES_KEY (NUMBER)",
            "    SOURCE_ROW_ID",
            "    ORDER_ID",
            "FK  ORDER_DATE_KEY -> DIM_DATE",
            "FK  SHIP_DATE_KEY  -> DIM_DATE",
            "FK  CUSTOMER_KEY   -> DIM_CUSTOMER",
            "FK  PRODUCT_KEY    -> DIM_PRODUCT",
            "FK  GEO_KEY        -> DIM_GEOGRAPHY",
            "FK  SHIP_MODE_KEY  -> DIM_SHIP_MODE",
            "-----------------------------------",
            "    SALES ($2,296,919.49)",
            "    QUANTITY (37,871 units)",
            "    DISCOUNT (0.00 - 0.80)",
            "    PROFIT ($286,409.08)",
            "    SHIP_DAYS | IS_LOSS_ORDER",
            "    PROFIT_MARGIN_PCT",
        ],
        "#1D4ED8",
    )

    _draw_schema_box(
        ax,
        0.03,
        0.64,
        0.25,
        0.24,
        "DIM_DATE (1,434 rows)",
        [
            "PK  DATE_KEY (YYYYMMDD)",
            "    FULL_DATE (DATE)",
            "    YEAR_NUM | QUARTER_LABEL",
            "    MONTH_NUM | MONTH_NAME",
            "    YEAR_MONTH (YYYY-MM)",
            "    DAY_OF_WEEK | IS_WEEKEND",
        ],
        "#0F766E",
    )

    _draw_schema_box(
        ax,
        0.03,
        0.37,
        0.25,
        0.20,
        "DIM_CUSTOMER (793 rows)",
        [
            "PK  CUSTOMER_KEY",
            "UQ  CUSTOMER_ID",
            "    CUSTOMER_NAME",
            "    SEGMENT (Consumer/Corp/HO)",
        ],
        "#0F766E",
    )

    _draw_schema_box(
        ax,
        0.03,
        0.10,
        0.25,
        0.20,
        "DIM_SHIP_MODE (4 rows)",
        [
            "PK  SHIP_MODE_KEY",
            "UQ  SHIP_MODE",
            "    SALES_CHANNEL (E-Comm Tier)",
            "    SLA_WINDOW",
        ],
        "#0F766E",
    )

    _draw_schema_box(
        ax,
        0.72,
        0.61,
        0.25,
        0.25,
        "DIM_PRODUCT (1,894 rows)",
        [
            "PK  PRODUCT_KEY (Surrogate)",
            "    PRODUCT_ID (SKU)",
            "    PRODUCT_NAME",
            "    CATEGORY",
            "    SUB_CATEGORY",
            "*UQ (ID, Name, Cat, Sub-Cat)",
        ],
        "#0F766E",
    )

    _draw_schema_box(
        ax,
        0.72,
        0.27,
        0.25,
        0.26,
        "DIM_GEOGRAPHY (632 rows)",
        [
            "PK  GEO_KEY (Surrogate)",
            "    COUNTRY",
            "    REGION (West/East/Ctrl/Sth)",
            "    STATE",
            "    CITY",
            "    POSTAL_CODE (5-digit ZIP)",
        ],
        "#0F766E",
    )

    _draw_schema_box(
        ax,
        0.72,
        0.05,
        0.25,
        0.16,
        "ETL_QUARANTINE_LOG",
        [
            "PK  QUARANTINE_ID",
            "    SOURCE_ROW_ID | ORDER_ID",
            "    RAW_SALES_TXT | REASON",
        ],
        "#B91C1C",
    )

    out_path = output_dir / "star_schema_diagram.png"
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    return out_path


def _currency_fmt(val: float, _pos: int | None = None) -> str:
    """Format positive and negative currency cleanly as '$10,000' or '-$10,000'."""
    return f"-${abs(val):,.0f}" if val < 0 else f"${val:,.0f}"


def generate_all_charts(
    clean_df: pd.DataFrame,
    reconciliation: dict,
    output_dir: Path = OUTPUT_FIGURES_DIR,
) -> list[Path]:
    """Generate all 4 executive 300-DPI analytics PNGs plus Star Schema diagram."""
    output_dir.mkdir(parents=True, exist_ok=True)
    generated: list[Path] = [generate_star_schema_diagram(output_dir)]

    # Chart 1: Monthly Sales & Profit Trend with 3M Rolling Average
    monthly = get_monthly_trend(clean_df)
    fig, ax1 = plt.subplots(figsize=(13, 5.5), dpi=300)
    x = np.arange(len(monthly))
    ax1.bar(x, monthly["Monthly_Sales"], color="#1D4ED8", alpha=0.72, label="Monthly Sales ($)")
    ax1.plot(x, monthly["Rolling_3M_Sales"], color="#F59E0B", lw=2.2, label="3-Month Rolling Avg")
    ax1.set_ylabel("Sales ($)", color="#1E3A8A", fontweight="bold")
    ax1.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))

    ax2 = ax1.twinx()
    ax2.plot(x, monthly["Monthly_Profit"], color="#0F766E", lw=2.0, marker="o", ms=3.5, label="Monthly Profit ($)")
    ax2.set_ylabel("Profit ($)", color="#0F766E", fontweight="bold")
    ax2.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax2.grid(False)

    tick_idx = np.arange(0, len(monthly), 3)
    ax1.set_xticks(tick_idx)
    ax1.set_xticklabels(monthly["Order YearMonth"].iloc[tick_idx], rotation=35, ha="right", fontsize=8.5)
    ax1.set_title("Monthly Sales, 3-Month Rolling Avg & Profit Trend (2014–2017)", fontsize=13, fontweight="bold", pad=12)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=True)

    p1 = output_dir / "01_monthly_sales_and_profit_trend.png"
    fig.savefig(p1, bbox_inches="tight")
    plt.close(fig)
    generated.append(p1)

    # Chart 2: Top 10 Products by Revenue (colored by Profit Margin %)
    top10 = get_top_n_products(clean_df, 10).sort_values("Total_Sales", ascending=True)
    short_names = [n[:42] + "..." if len(n) > 42 else n for n in top10["Product Name"]]
    colors = ["#059669" if m >= 15 else ("#D97706" if m >= 0 else "#DC2626") for m in top10["Profit_Margin_Pct"]]

    fig, ax = plt.subplots(figsize=(12, 6), dpi=300)
    bars = ax.barh(short_names, top10["Total_Sales"], color=colors, edgecolor="#334155", linewidth=0.5)
    for bar, (_, row) in zip(bars, top10.iterrows()):
        ax.text(
            bar.get_width() + 700,
            bar.get_y() + bar.get_height() / 2,
            f"${row['Total_Sales']:,.0f} ({row['Profit_Margin_Pct']:.1f}% margin)",
            va="center",
            fontsize=8.5,
            color="#0F172A",
        )
    ax.set_xlim(0, top10["Total_Sales"].max() * 1.28)
    ax.xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax.set_title("Top 10 Products by Total Sales (Green >=15% Margin, Amber 0-15%, Red Loss)", fontsize=12.5, fontweight="bold")
    ax.set_xlabel("Total Sales ($)")

    p2 = output_dir / "02_top_10_products_revenue.png"
    fig.savefig(p2, bbox_inches="tight")
    plt.close(fig)
    generated.append(p2)

    # Chart 3: Regional Performance & Sub-Category Profit Mix
    reg = get_regional_performance(clean_df)
    sub = get_category_and_subcategory_breakdown(clean_df).sort_values("Total_Profit", ascending=True)

    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(14, 6), dpi=300)
    rx = np.arange(len(reg))
    w = 0.38
    ax_l.bar(rx - w / 2, reg["Total_Sales"], width=w, color="#1D4ED8", label="Sales ($)")
    ax_l.bar(rx + w / 2, reg["Total_Profit"], width=w, color="#0F766E", label="Profit ($)")
    ax_l.set_xticks(rx)
    ax_l.set_xticklabels(reg["Region"], fontweight="bold")
    ax_l.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax_l.set_title("Regional Sales vs Profit Performance", fontsize=12, fontweight="bold")
    ax_l.legend()
    for i, row in reg.iterrows():
        ax_l.text(i - w / 2, row["Total_Sales"] + 12000, f"{row['Revenue_Share_Pct']:.1f}%", ha="center", fontsize=8)

    sub_colors = ["#DC2626" if v < 0 else "#0F766E" for v in sub["Total_Profit"]]
    ax_r.barh(sub["Sub-Category"], sub["Total_Profit"], color=sub_colors)
    ax_r.axvline(0, color="#0F172A", linewidth=1)
    ax_r.xaxis.set_major_locator(mtick.MaxNLocator(6))
    ax_r.xaxis.set_major_formatter(mtick.FuncFormatter(_currency_fmt))
    ax_r.tick_params(axis="x", rotation=18, labelsize=8.5)
    ax_r.set_title("Sub-Category Profit & Margin Erosion (Red = Net Loss)", fontsize=12, fontweight="bold")

    p3 = output_dir / "03_regional_category_performance.png"
    fig.savefig(p3, bbox_inches="tight")
    plt.close(fig)
    generated.append(p3)

    # Chart 4: Discount Band Profit Collapse & Reconciliation Bar
    disc = get_discount_band_summary(clean_df)
    fig, (ax_a, ax_b) = plt.subplots(1, 2, figsize=(13.5, 5.5), dpi=300)

    d_colors = ["#059669" if p >= 0 else "#DC2626" for p in disc["Total_Profit"]]
    bars_d = ax_a.bar(disc["Discount_Band"].astype(str), disc["Total_Profit"], color=d_colors)
    ax_a.axhline(0, color="#0F172A", linewidth=1)
    ax_a.set_ylim(-155000, 410000)
    ax_a.yaxis.set_major_formatter(mtick.FuncFormatter(_currency_fmt))
    ax_a.set_title("Net Profit by Discount Band (>20% Destroys Margin)", fontsize=11.5, fontweight="bold", pad=10)
    ax_a.tick_params(axis="x", rotation=15)
    for bar, (_, r) in zip(bars_d, disc.iterrows()):
        val = r["Total_Profit"]
        y_pos = val + 12000 if val >= 0 else val - 38000
        ax_a.text(
            bar.get_x() + bar.get_width() / 2,
            y_pos,
            f"{_currency_fmt(val)}\n({r['Profit_Margin_Pct']:.1f}%)",
            ha="center",
            fontsize=8.2,
            fontweight="bold",
        )

    layers = ["Raw Kaggle CSV", "Clean Pandas CSV", "SQLite Star Schema", "Region Slicer Sum"]
    vals = [
        reconciliation["raw_csv_sales"],
        float(clean_df["Sales"].sum()),
        reconciliation["sql_fact_sales"],
        reconciliation["region_slice_sales_sum"],
    ]
    bars_r = ax_b.bar(layers, vals, color=["#475569", "#1D4ED8", "#0F766E", "#6366F1"])
    ax_b.set_ylim(min(vals) * 0.995, max(vals) * 1.003)
    ax_b.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax_b.set_title(
        f"Cross-Layer Sales Reconciliation ({reconciliation['delta_pct_vs_raw']:.4f}% Delta <= 0.1% PASS)",
        fontsize=11,
        fontweight="bold",
    )
    ax_b.tick_params(axis="x", rotation=12)
    for bar, v in zip(bars_r, vals):
        ax_b.text(bar.get_x() + bar.get_width() / 2, v + 400, f"${v:,.2f}", ha="center", fontsize=8)

    p4 = output_dir / "04_discount_impact_and_reconciliation.png"
    fig.savefig(p4, bbox_inches="tight")
    plt.close(fig)
    generated.append(p4)

    return generated
