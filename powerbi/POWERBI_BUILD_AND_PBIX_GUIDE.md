# Power BI Desktop Build & `.pbix` Export Guide

> **Environment Transparency Note:** Power BI Desktop is not installed in the generation environment, so this repository delivers the complete **Power BI Project (`.pbip`)**, **TMSL Semantic Model (`model.bim`)**, **DAX Measures (`dax_measures.dax`)**, **Power Query M Scripts (`power_query_m.pq`)**, **Report Theme (`retail_executive_theme.json`)**, and an interactive **Streamlit Mirror (`app.py`)**. Opening the `.pbip` in Power BI Desktop and clicking **File → Save As → `.pbix`** produces the compiled VertiPaq `.pbix` artifact in under 60 seconds.

## 1. Prerequisites
1. Run the Python pipeline first so `data/processed/*.csv` exists:
   ```bash
   python run_pipeline.py
   ```
2. Install **Microsoft Power BI Desktop** (Windows).

## 2. Open & Compile into `.pbix`
1. Double-click `powerbi/SalesPerformanceDashboard.pbip`.
2. In Power BI Desktop, go to **Home → Transform data → Edit parameters** and verify `pProcessedFolder` points to your local `data/processed` folder (or switch to `Oracle.Database(...)` using `powerbi/power_query_m.pq`).
3. Click **Home → Refresh** to load all Star Schema tables (`fact_sales`, `dim_date`, `dim_customer`, `dim_product`, `dim_geography`, `dim_ship_mode`) into the VertiPaq engine.
4. Click **View → Themes → Browse for themes** and select `powerbi/retail_executive_theme.json`.
5. Click **File → Save As → Power BI Desktop file (`.pbix`)** to save `SalesPerformanceDashboard.pbix`.

## 3. Recommended Report Layout (3 Pages, 6 KPIs, 5 Slicers, Drill-Down)
- **Top Slicer Bar (5 Slicers):** `dim_geography[region]`, `dim_product[category]`, `dim_customer[segment]`, `dim_ship_mode[ship_mode]`, `dim_date[year_num]`
- **Page 1 — Executive Sales Overview:**
  - **6 KPI Cards:** `[Total Sales]`, `[Total Profit]`, `[Profit Margin %]`, `[Total Orders]`, `[Average Order Value]`, `[Total Units Sold]`
  - **Trend Visual:** Line & Clustered Column Chart (`dim_date[year_month]` vs `[Total Sales]` and `[Total Profit]`) with `Calendar Hierarchy` drill-down (`Year → Quarter → Year-Month → Date`)
  - **Top 10 Products:** Horizontal Bar Chart (`dim_product[product_name]` by `[Total Sales]`, Top N = 10 filter by `[Total Sales]`)
  - **Regional Performance:** Clustered Bar / Map (`dim_geography[region]` by `[Total Sales]` & `[Profit Margin %]`)
- **Page 2 — Geography & Product Drill-Down:**
  - Matrix visual with `Geography Hierarchy` (`Region → State → City`) and `Product Hierarchy` (`Category → Sub-Category → Product Name`)
- **Page 3 — Reconciliation & Discount Risk:**
  - Scatter / Table showing `fact_sales[discount]` vs `[Profit Margin %]` and `[Loss Order Rate %]`
  - Verify `Total Sales` card equals `$2,296,919.49` (`9,993` rows) matching `VW_KPI_EXECUTIVE_SUMMARY` (`0.00%` drift) and raw CSV (`0.0122%` delta, well below `0.1%`).
