# Sales Performance Dashboard (Retail & E-Commerce)

An industry-grade, end-to-end **Retail & E-Commerce Sales Analytics & Reconciliation Platform** built with **Python (`pandas`)**, **Oracle SQL (Star Schema DDL, SQL\*Loader, Window Functions, Reconciliation Views)**, **Power BI Project (`.pbip` / TMSL / DAX / Power Query M)**, and an interactive **Streamlit + Plotly Mirror**.

Every metric reconciles across **Raw Kaggle CSV → Clean Pandas Output → SQL Star Schema Warehouse → Interactive Dashboard** within **`0.0122%`** (far tighter than the `0.1%` acceptance gate, with **`$0.00` drift** between the SQL warehouse, Region slicer totals, and BI layer).

---

## Executive KPI Scorecard & Acceptance Verification

| KPI / Criterion | Target | Verified Production Value |
|---|---|---|
| **Total Sales (Gross Revenue)** | Match source within `0.1%` | **$2,296,919.49** (`0.0122%` vs Raw `$2,297,200.86` after quarantining 1 duplicate) |
| **Total Profit** | Net operating profit | **$286,409.08** |
| **Profit Margin %** | Portfolio profitability | **12.47%** |
| **Total Orders** | Unique orders | **5,009** (`9,993` verified order lines) |
| **Average Order Value (AOV)** | Revenue / Order | **$458.56** |
| **Total Units Sold** | Aggregate quantity | **37,871** (`1,870` loss-making lines flagged `IS_LOSS_ORDER = 1`) |
| **KPIs & Interactive Slicers** | `>= 5` KPIs, `>= 3` slicers | **6 KPI cards** + **5 slicers** (`Region`, `Category`, `Segment`, `Ship Mode`, `Date Range`) |
| **Top 10 Products & Monthly Trend** | Python & SQL exact parity | **10/10 Top Products** & **48/48 Months** (`2014-01` to `2017-12`) verified |

---

## Architecture & Kimball Star Schema

![Kimball Star Schema Diagram](outputs/figures/star_schema_diagram.png)

### Key Data Engineering Safeguard
Profiling the raw Kaggle Sample Superstore dataset (`9,994` rows) uncovered two subtle schema traps:
1. **32 `Product ID` values** map to 2 different `Product Name` strings (`1,862` IDs vs `1,894` unique `(Product ID, Product Name, Category, Sub-Category)` tuples).
2. **1 `Postal Code`** maps to multiple cities.

Using synthetic surrogate keys (`PRODUCT_KEY`, `GEO_KEY`) over composite natural keys prevents `ORA-00001` unique-constraint failures and guarantees **zero join fan-out** (`9,993` clean rows = `9,993` fact rows).

---

## Analytical Previews

| Monthly Revenue & Profit Trend | Top 10 Products by Sales |
|---|---|
| ![Monthly Trend](outputs/figures/01_monthly_sales_and_profit_trend.png) | ![Top 10 Products](outputs/figures/02_top_10_products_revenue.png) |

| Regional & Sub-Category Performance | Discount Margin Collapse & Reconciliation |
|---|---|
| ![Regional & Category](outputs/figures/03_regional_category_performance.png) | ![Discount & Reconciliation](outputs/figures/04_discount_impact_and_reconciliation.png) |

---

## Repository Structure

```text
sales-performance-dashboard/
├── app.py                                      # Interactive Streamlit + Plotly Dashboard (6 KPIs, 5 Slicers, Drill-Down)
├── run_pipeline.py                             # End-to-end ETL, SQLite Star Schema mirror, charts & reporting CLI
├── requirements.txt
├── data/
│   ├── raw/kaggle_superstore.csv               # Authentic 9,994-row Kaggle Sample Superstore CSV ($2,297,200.86)
│   ├── test_fixtures/dirty_retail_test_batch.csv # 116-row QA stress test (nulls, dups, negatives, bad dates/currency)
│   └── processed/                              # Clean CSV, Star Schema CSVs, quarantine log, sales_warehouse.db
├── notebooks/
│   └── 01_retail_sales_cleaning_and_eda.ipynb  # Executed EDA, profiling & reconciliation notebook
├── sql/oracle/
│   ├── 01_ddl_star_schema.sql                  # Oracle 19c/21c/23ai Star Schema DDL + constraints + indexes
│   ├── 02_superstore_stg.ctl                   # SQL*Loader bulk ingestion control file
│   ├── 02_load_and_transform.sql               # Quarantine ELT + MERGE dimensions + deduplicated FACT_SALES load
│   ├── 03_analytical_queries.sql               # Joins, ROLLUP, RANK(), LAG(), Running YTD & Pareto 80/20 queries
│   └── 04_views_and_reconciliation.sql         # Executive views & VW_RECONCILIATION_AUDIT gate
├── powerbi/
│   ├── SalesPerformanceDashboard.pbip          # Power BI Project pointer
│   ├── SalesPerformanceDashboard.SemanticModel/# TMSL model.bim (Star Schema, hierarchies, 12 DAX measures)
│   ├── SalesPerformanceDashboard.Report/       # 3-page PBIR-Legacy layout + custom retail theme
│   ├── dax_measures.dax                        # Standalone DAX measure library
│   ├── power_query_m.pq                        # Power Query M scripts (CSV & Oracle Database connectors)
│   └── POWERBI_BUILD_AND_PBIX_GUIDE.md         # Step-by-step instructions to save compiled .pbix in Power BI Desktop
├── src/
│   ├── config.py                               # Schema rules, thresholds, reconciliation tolerance (0.1%)
│   ├── cleaning_pipeline.py                    # Pandas cleaning, normalization, quarantine & Star Schema builder
│   ├── oracle_mirror.py                        # Local SQLite 3.50 Star Schema mirror & SQL view verifier
│   ├── analytics.py                            # KPIs, Top 10, Monthly Trend, Regional Drill-Down & Pareto
│   ├── visualizations.py                       # 300-DPI PNG chart & Star Schema ERD generator
│   ├── reporting.py                            # Multi-sheet Excel KPI workbook, JSON audits & Markdown reports
│   └── pdf_reports.py                          # Academic Project Report (7p) & Dataset Proof (2p) PDF generator
├── docs/
│   ├── problem_statement_and_kpis.md           # Business problem, KPI definitions & acceptance criteria
│   ├── star_schema_diagram.md                  # Mermaid ERD & surrogate-key design rationale
│   ├── data_quality_report.md                  # Production + Dirty-Batch QA audit & reconciliation matrix
│   ├── executive_insights.md                   # Data-backed insights & pricing/inventory recommendations
│   └── antigravity_demo_video_prompt.md        # Copy-paste Antigravity demo video prompt & storyboard
├── outputs/
│   ├── figures/                                # 300-DPI PNG charts, Star Schema & PDF composite dashboards
│   └── reports/                                # Submission PDFs, sales_kpi_workbook.xlsx & reconciliation JSONs
└── tests/
    └── test_sales_pipeline.py                  # Automated QA suite (7 tests covering all edge cases)
```

---

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the full ETL, Star Schema build, SQL reconciliation, charts & reporting pipeline
python run_pipeline.py

# 3. Run automated QA & reconciliation tests
python -m unittest discover -s tests -v

# 4. Launch the interactive dashboard (mirroring Power BI KPIs, slicers & drill-down)
streamlit run app.py
```

---

## Key Business Findings

1. **Discounting >20% Destroys Profit:** Full-price orders (`0%` discount) earn **+$320,987.60** at a **29.51% margin** with `0%` loss lines, whereas orders discounted `>20%` (`1,392` lines) lose **-$135,364.00** overall — with a **100% loss rate** above `40%` discount (`-77.40%` margin).
2. **Furniture Sub-Category Drag:** `Tables` (**-$17,725.48** net loss, `26.1%` avg discount) and `Bookcases` (**-$3,472.56** net loss) offset strong gains in `Copiers`, `Phones`, and `Accessories`.
3. **Regional Margin Divergence:** **West** leads revenue (**$725,457.82**, `31.58%` share) and margin (**14.94%**), while **Central** lags at **7.92%** margin despite **$501,239.89** in sales.
4. **Pareto Concentration:** **420 of 1,850 products (22.7%)** generate **80% of total revenue**, led by `Canon imageCLASS 2200 Advanced Copier` (**$61,599.82** sales, `40.91%` margin).

---

## Environment Scope & Tooling Notes

- **Oracle SQL:** All 5 Oracle SQL scripts (`sql/oracle/*.sql` and `.ctl`) target **Oracle Database 19c/21c/23ai** syntax. Because no local Oracle instance is installed in this build environment, SQL Star Schema joins, `GROUP BY`, `RANK()`, `LAG()`, `SUM() OVER`, views, and reconciliation gates are executed and verified locally via `src/oracle_mirror.py` (SQLite 3.50 mirror).
- **Power BI (`.pbix`):** Because Power BI Desktop is not installed in this build environment, compiling a proprietary VertiPaq binary `.pbix` requires opening [`powerbi/SalesPerformanceDashboard.pbip`](powerbi/SalesPerformanceDashboard.pbip) in Microsoft Power BI Desktop on Windows and choosing **File → Save As → `.pbix`** (see [`powerbi/POWERBI_BUILD_AND_PBIX_GUIDE.md`](powerbi/POWERBI_BUILD_AND_PBIX_GUIDE.md)). All semantic model definitions, DAX measures, Power Query M scripts, and visuals are included, alongside the live [`app.py`](app.py) Streamlit dashboard.
