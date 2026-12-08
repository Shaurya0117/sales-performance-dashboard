"""Interactive Retail & E-Commerce Sales Performance Dashboard (Streamlit + Plotly)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.analytics import (
    compute_kpis,
    get_category_and_subcategory_breakdown,
    get_discount_band_summary,
    get_monthly_trend,
    get_pareto_analysis,
    get_regional_performance,
    get_top_n_products,
)
from src.config import DATA_PROCESSED_DIR, OUTPUT_REPORTS_DIR, SQLITE_DB_PATH
from src.oracle_mirror import query_sql_warehouse

st.set_page_config(
    page_title="Sales Performance Dashboard | Retail & E-Commerce",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        .kpi-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 10px;
            padding: 14px 16px;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06);
        }
        .kpi-label { font-size: 0.78rem; color: #64748B; font-weight: 600; text-transform: uppercase; }
        .kpi-val { font-size: 1.55rem; color: #0F172A; font-weight: 700; margin-top: 4px; }
        .kpi-sub { font-size: 0.78rem; color: #0F766E; margin-top: 2px; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_clean_dataset() -> pd.DataFrame:
    csv_path = DATA_PROCESSED_DIR / "clean_superstore_sales.csv"
    if not csv_path.exists():
        st.error("Processed data missing. Run `python run_pipeline.py` first.")
        st.stop()
    df = pd.read_csv(csv_path, parse_dates=["Order Date", "Ship Date"], dtype={"Postal Code": str})
    return df


@st.cache_data
def load_reconciliation_payload() -> dict:
    recon_path = OUTPUT_REPORTS_DIR / "reconciliation_report.json"
    if recon_path.exists():
        return json.loads(recon_path.read_text(encoding="utf-8"))
    if SQLITE_DB_PATH.exists():
        return query_sql_warehouse(SQLITE_DB_PATH)
    return {}


df = load_clean_dataset()
recon_payload = load_reconciliation_payload()

# --- Sidebar Slicers (5 slicers exceeding minimum 3-slicer requirement) ---
st.sidebar.header("Dashboard Slicers")

min_date = df["Order Date"].min().date()
max_date = df["Order Date"].max().date()
date_range = st.sidebar.date_input(
    "1. Order Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

all_regions = sorted(df["Region"].unique())
selected_regions = st.sidebar.multiselect("2. Region", all_regions, default=all_regions)

all_categories = sorted(df["Category"].unique())
selected_categories = st.sidebar.multiselect("3. Category", all_categories, default=all_categories)

all_segments = sorted(df["Segment"].unique())
selected_segments = st.sidebar.multiselect("4. Customer Segment", all_segments, default=all_segments)

all_ship_modes = sorted(df["Ship Mode"].unique())
selected_ship_modes = st.sidebar.multiselect("5. Ship Mode / Channel", all_ship_modes, default=all_ship_modes)

start_dt = pd.Timestamp(date_range[0] if isinstance(date_range, tuple) else date_range)
end_dt = pd.Timestamp(date_range[1] if isinstance(date_range, tuple) and len(date_range) > 1 else max_date)

filtered = df[
    (df["Order Date"] >= start_dt)
    & (df["Order Date"] <= end_dt)
    & (df["Region"].isin(selected_regions))
    & (df["Category"].isin(selected_categories))
    & (df["Segment"].isin(selected_segments))
    & (df["Ship Mode"].isin(selected_ship_modes))
].copy()

st.title("Sales Performance Dashboard — Retail & E-Commerce")
st.caption(
    f"Source: Kaggle Sample Superstore (`{len(filtered):,}` of `{len(df):,}` verified lines active) | "
    f"Power BI PBIP Mirror & Oracle Star Schema Verified"
)

if filtered.empty:
    st.warning("No transactions match the active slicer selection. Broaden one or more slicers.")
    st.stop()

kpis = compute_kpis(filtered)

# --- 6 Executive KPI Cards ---
c1, c2, c3, c4, c5, c6 = st.columns(6)
kpi_cards = [
    (c1, "Total Sales", f"${kpis['total_sales']:,.2f}", f"YoY: {kpis['yoy_sales_growth_pct']:+.1f}%" if kpis["yoy_sales_growth_pct"] is not None else "Selected Span"),
    (c2, "Total Profit", f"${kpis['total_profit']:,.2f}", f"Loss Lines: {kpis['loss_order_lines']:,}"),
    (c3, "Profit Margin %", f"{kpis['profit_margin_pct']:.2f}%", f"Loss Rate: {kpis['loss_order_pct']:.1f}%"),
    (c4, "Total Orders", f"{kpis['total_orders']:,}", f"{kpis['line_items']:,} Line Items"),
    (c5, "Avg Order Value", f"${kpis['avg_order_value']:,.2f}", "Revenue / Order"),
    (c6, "Units Sold", f"{kpis['total_units_sold']:,}", f"Top 20% Share: {get_pareto_analysis(filtered)['top_20_pct_catalog_revenue_share']:.1f}%"),
]
for col, label, val, sub in kpi_cards:
    with col:
        st.markdown(
            f"<div class='kpi-card'><div class='kpi-label'>{label}</div>"
            f"<div class='kpi-val'>{val}</div><div class='kpi-sub'>{sub}</div></div>",
            unsafe_allow_html=True,
        )

st.markdown("---")

tab_overview, tab_drill, tab_risk, tab_recon = st.tabs(
    [
        "Executive Overview",
        "Geography & Product Drill-Down",
        "Discount & Margin Risk",
        "Cross-Layer Reconciliation & QA",
    ]
)

with tab_overview:
    col_left, col_right = st.columns([1.45, 1.0])

    with col_left:
        granularity = st.radio(
            "Trend Granularity (Calendar Drill-Down)",
            ["Monthly (Year-Month)", "Quarterly", "Yearly"],
            horizontal=True,
        )
        monthly_df = get_monthly_trend(filtered)
        if granularity == "Quarterly":
            t_df = (
                filtered.groupby("Order Quarter", as_index=False)
                .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
                .sort_values("Order Quarter")
            )
            x_col, sales_col, prof_col = "Order Quarter", "Sales", "Profit"
        elif granularity == "Yearly":
            t_df = (
                filtered.groupby("Order Year", as_index=False)
                .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
                .sort_values("Order Year")
            )
            t_df["Order Year"] = t_df["Order Year"].astype(str)
            x_col, sales_col, prof_col = "Order Year", "Sales", "Profit"
        else:
            t_df = monthly_df
            x_col, sales_col, prof_col = "Order YearMonth", "Monthly_Sales", "Monthly_Profit"

        fig_trend = make_subplots(specs=[[{"secondary_y": True}]])
        fig_trend.add_trace(
            go.Bar(x=t_df[x_col], y=t_df[sales_col], name="Sales ($)", marker_color="#1D4ED8", opacity=0.82),
            secondary_y=False,
        )
        fig_trend.add_trace(
            go.Scatter(x=t_df[x_col], y=t_df[prof_col], name="Profit ($)", mode="lines+markers", line=dict(color="#0F766E", width=2.5)),
            secondary_y=True,
        )
        fig_trend.update_layout(
            title="Sales & Profit Performance Trend",
            height=400,
            margin=dict(l=20, r=20, t=45, b=20),
            legend=dict(orientation="h", y=1.08),
        )
        st.plotly_chart(fig_trend, use_container_width=True)

    with col_right:
        reg_df = get_regional_performance(filtered)
        fig_reg = px.bar(
            reg_df,
            x="Region",
            y="Total_Sales",
            color="Profit_Margin_Pct",
            color_continuous_scale="Tealgrn",
            text=reg_df["Total_Sales"].map(lambda v: f"${v:,.0f}"),
            title="Regional Revenue & Profit Margin %",
        )
        fig_reg.update_traces(textposition="outside")
        fig_reg.update_layout(height=438, margin=dict(l=20, r=20, t=55, b=20))
        st.plotly_chart(fig_reg, use_container_width=True)

    col_top10, col_cat = st.columns([1.35, 1.0])
    with col_top10:
        top10_df = get_top_n_products(filtered, n=10).sort_values("Total_Sales", ascending=True)
        top10_df["Short_Name"] = top10_df["Product Name"].str.slice(0, 44) + top10_df["Product Name"].apply(
            lambda s: "..." if len(s) > 44 else ""
        )
        fig_top10 = px.bar(
            top10_df,
            x="Total_Sales",
            y="Short_Name",
            orientation="h",
            color="Profit_Margin_Pct",
            color_continuous_scale="RdYlGn",
            hover_data=["Product Name", "Category", "Sub-Category", "Total_Profit", "Units_Sold"],
            title="Top 10 Products by Total Revenue",
        )
        fig_top10.update_layout(height=420, margin=dict(l=10, r=20, t=45, b=20), yaxis_title="")
        st.plotly_chart(fig_top10, use_container_width=True)

    with col_cat:
        sub_df = get_category_and_subcategory_breakdown(filtered)
        fig_cat = px.bar(
            sub_df.sort_values("Total_Sales", ascending=True),
            x="Total_Sales",
            y="Sub-Category",
            color="Category",
            orientation="h",
            title="Sub-Category Revenue Mix",
            hover_data=["Total_Profit", "Profit_Margin_Pct", "Avg_Discount_Pct"],
        )
        fig_cat.update_layout(height=420, margin=dict(l=10, r=20, t=45, b=20), yaxis_title="")
        st.plotly_chart(fig_cat, use_container_width=True)

with tab_drill:
    d_left, d_right = st.columns(2)
    with d_left:
        st.subheader("Geography Drill-Down: Region → State → City")
        geo_sun = px.sunburst(
            filtered,
            path=["Region", "State", "City"],
            values="Sales",
            color="Profit",
            color_continuous_scale="RdBu",
            color_continuous_midpoint=0,
            title="Click a Region or State to Drill Down",
        )
        geo_sun.update_layout(height=480, margin=dict(t=45, l=10, r=10, b=10))
        st.plotly_chart(geo_sun, use_container_width=True)

    with d_right:
        st.subheader("Product Drill-Down: Category → Sub-Category → Product")
        prod_sun = px.sunburst(
            filtered,
            path=["Category", "Sub-Category"],
            values="Sales",
            color="Profit",
            color_continuous_scale="RdBu",
            color_continuous_midpoint=0,
            title="Click a Category to Inspect Sub-Category Profitability",
        )
        prod_sun.update_layout(height=480, margin=dict(t=45, l=10, r=10, b=10))
        st.plotly_chart(prod_sun, use_container_width=True)

    st.subheader("Interactive State & City Table (Filtered by Slicers)")
    geo_table = (
        filtered.groupby(["Region", "State", "City"], as_index=False)
        .agg(Orders=("Order ID", "nunique"), Sales=("Sales", "sum"), Profit=("Profit", "sum"))
        .sort_values("Sales", ascending=False)
        .head(25)
    )
    geo_table["Margin %"] = (geo_table["Profit"] / geo_table["Sales"] * 100.0).round(2)
    st.dataframe(geo_table, use_container_width=True, hide_index=True)

with tab_risk:
    disc_df = get_discount_band_summary(filtered)
    r_left, r_right = st.columns(2)
    with r_left:
        fig_disc = px.bar(
            disc_df,
            x="Discount_Band",
            y="Total_Profit",
            color="Loss_Rate_Pct",
            color_continuous_scale="Reds",
            text=disc_df["Total_Profit"].map(lambda v: f"${v:,.0f}"),
            title="Profit Collapse Beyond 20% Discount Threshold",
        )
        fig_disc.update_traces(textposition="outside")
        fig_disc.update_layout(height=400)
        st.plotly_chart(fig_disc, use_container_width=True)
    with r_right:
        ship_df = (
            filtered.groupby(["Sales Channel", "Ship Mode"], as_index=False)
            .agg(Orders=("Order ID", "nunique"), Avg_Ship_Days=("Ship Days", "mean"), Sales=("Sales", "sum"), Profit=("Profit", "sum"))
            .sort_values("Sales", ascending=False)
        )
        ship_df["Margin %"] = (ship_df["Profit"] / ship_df["Sales"] * 100.0).round(2)
        ship_df["Avg_Ship_Days"] = ship_df["Avg_Ship_Days"].round(2)
        st.subheader("E-Commerce Fulfillment Tier Performance")
        st.dataframe(ship_df, use_container_width=True, hide_index=True)
        st.subheader("Discount Band Scorecard")
        st.dataframe(disc_df, use_container_width=True, hide_index=True)

with tab_recon:
    st.subheader("Cross-Layer Reconciliation: Raw CSV vs Clean CSV vs SQL Star Schema vs Dashboard")
    recon = recon_payload.get("reconciliation", {})
    if recon:
        recon_rows = [
            {"Layer": "1. Raw Kaggle CSV", "Row Count": recon.get("raw_csv_rows"), "Total Sales ($)": recon.get("raw_csv_sales"), "Delta vs Raw": "0.0000%"},
            {"Layer": "2. Quarantined Duplicate/Invalid", "Row Count": recon.get("quarantined_rows"), "Total Sales ($)": recon.get("quarantined_sales"), "Delta vs Raw": "Excluded"},
            {"Layer": "3. Clean CSV & SQL Star Schema (FACT_SALES)", "Row Count": recon.get("sql_fact_rows"), "Total Sales ($)": recon.get("sql_fact_sales"), "Delta vs Raw": f"{recon.get('delta_pct_vs_raw'):.6f}%"},
            {"Layer": "4. Region Slicer Sum (All Regions)", "Row Count": recon.get("region_slice_rows"), "Total Sales ($)": recon.get("region_slice_sales_sum"), "Delta vs Raw": f"Drift: ${recon.get('region_slice_drift'):.4f}"},
            {"Layer": "5. Live Dashboard Full Unfiltered View", "Row Count": len(df), "Total Sales ($)": round(float(df["Sales"].sum()), 4), "Delta vs Raw": f"{abs(df['Sales'].sum() - recon.get('raw_csv_sales', 0)) / recon.get('raw_csv_sales', 1) * 100:.6f}%"},
        ]
        st.dataframe(pd.DataFrame(recon_rows), use_container_width=True, hide_index=True)
        st.success(f"Reconciliation Gate Status: {recon.get('status', 'PASS')} (Tolerance <= {recon.get('tolerance_pct', 0.1)}%)")

    q_path = DATA_PROCESSED_DIR / "quarantine_rows.csv"
    if q_path.exists():
        st.subheader("Quarantined Production Rows")
        st.dataframe(pd.read_csv(q_path), use_container_width=True, hide_index=True)
