# Sales Performance Dashboard (Retail & E-Commerce)

**Live Interactive Dashboard:** https://sales-performance-dashboard-shaurya.streamlit.app/

An industry-grade, end-to-end **Indian Retail & E-Commerce Sales Analytics & Reconciliation Platform** built on the **7,084-row College Retail Customer Sales CSV (`data/raw/retail_customer_sales_dataset.csv`, 1.28 MB)** using **Python (`pandas`)**, **Oracle SQL (Star Schema DDL, SQL\*Loader, Window Functions, Reconciliation Views)**, **Power BI Project (`.pbip` / TMSL / DAX / Power Query M)**, and a live **Streamlit + Plotly Cloud App**.

After quarantining `84` duplicate transactions (`61` exact + `23` format-variant duplicates totaling `₹788,081.82`), standardizing `426` region/gender casing anomalies (`Sth`, `Nort`, `M`, `F`), parsing `952` non-ISO dates (`DD-Mon-YYYY`, `DD/MM/YYYY`, `MM-DD-YYYY`), mathematically recovering `76` corrupted/null discounts (`0.00` residual), and remediating `120` delivery anomalies, every metric reconciles across **Clean CSV → SQL Star Schema (`FACT_SALES`) → Region Slicer Sum → Interactive Dashboard** with **`0.0000%` drift (`<= 0.1%` gate PASS)** and **`₹0.00` accounting residual** against the raw source.

---

## Executive KPI Scorecard & Acceptance Verification

| KPI / Criterion | Target | Verified Production Value |
|---|---|---|
| **Total Net Sales** | Reconcile within `0.1%` | **₹76,731,189.27** (`0.0000%` vs dedup source; `₹77.52M raw - ₹788K dups = ₹76.73M`) |
| **Total Profit & Gross Margin** | Profitability scorecard | **₹25,127,882.66** (**32.75%** margin; Total Cost **₹51,603,306.61**) |
| **Total Orders (Unique)** | Deduplicated transactions | **7,000** (`1,576` unique customers across `48` Indian cities & `16` states) |
| **Average Order Value (AOV)** | Net Sales / Orders | **₹10,961.60** |
| **Total Units Sold** | Aggregate quantity | **21,068** |
| **Return Rate & Exposure** | Reverse-logistics tracking | **12.57%** (`880` returned orders) |
| **KPIs & Interactive Slicers** | `>= 5` KPIs, `>= 3` slicers | **6 KPI cards** + **5 slicers** (`Region`, `Category`, `Segment`, `Payment Method`, `Date Range`) |
| **Top 10 Products & Monthly Trend** | Python & SQL exact parity | **10/10 Top Products** & **24/24 Months** (`2023-01` to `2024-12`) verified |

---

## Architecture & Kimball Star Schema

![Kimball Star Schema Diagram](outputs/figures/star_schema_diagram.png)

### Key Data Engineering Safeguard
Profiling `retail_customer_sales_dataset.csv` revealed that **1,296 `Customer_ID` profiles** purchase across multiple `Customer_Segment` tiers (`Consumer`, `Corporate`, `Home Office`). Modeling `Customer_Segment`, `Payment_Method`, and `Delivery_Mode` in **`DIM_CHANNEL_SEGMENT`** keeps **`DIM_CUSTOMER`** strictly `1:1` on `Customer_ID` (`1,576` rows) and guarantees **zero join fan-out** (`7,000` clean rows = `7,000` fact rows).

---

## Analytical Previews

| Monthly Revenue & Profit Trend | Top 10 Products by Sales |
|---|---|
| ![Monthly Trend](outputs/figures/01_monthly_sales_and_profit_trend.png) | ![Top 10 Products](outputs/figures/02_top_10_products_revenue.png) |

| Regional & Category Performance | Payment Methods & Cross-Layer Reconciliation |
|---|---|
| ![Regional & Category](outputs/figures/03_regional_category_performance.png) | ![Payment & Reconciliation](outputs/figures/04_payment_and_reconciliation.png) |

---

## Repository Structure

```text
sales-performance-dashboard/
├── app.py                                      # Interactive Streamlit + Plotly Dashboard (6 KPIs, 5 Slicers, Drill-Down)
├── run_pipeline.py                             # End-to-end ETL, SQLite Star Schema mirror, charts & reporting CLI
├── requirements.txt
├── data/
│   ├── raw/retail_customer_sales_dataset.csv   # 7,084-row college retail CSV (1.28 MB, dirty anomalies included)
│   ├── test_fixtures/dirty_retail_test_batch.csv # 114-row QA stress test (nulls, dups, negatives, impossible dates)
│   └── processed/                              # Clean CSV, Star Schema CSVs, quarantine log, sales_warehouse.db
├── notebooks/
│   └── 01_retail_sales_cleaning_and_eda.ipynb  # Executed EDA, profiling & reconciliation notebook
├── sql/oracle/
│   ├── 01_ddl_star_schema.sql                  # Oracle 19c/21c/23ai Star Schema DDL + constraints + indexes
│   ├── 02_retail_sales_stg.ctl                 # SQL*Loader bulk ingestion control file
│   ├── 02_load_and_transform.sql               # Quarantine ELT + MERGE dimensions + deduplicated FACT_SALES load
│   ├── 03_analytical_queries.sql               # Joins, ROLLUP, RANK(), LAG(), Running YTD & Delivery SLA queries
│   └── 04_views_and_reconciliation.sql         # Executive views & VW_RECONCILIATION_AUDIT gate
├── powerbi/
│   ├── SalesPerformanceDashboard.pbip          # Power BI Project pointer
│   ├── SalesPerformanceDashboard.SemanticModel/# TMSL model.bim (Star Schema, hierarchies, 13 DAX measures)
│   ├── SalesPerformanceDashboard.Report/       # 3-page PBIR-Legacy layout + custom retail theme
│   ├── dax_measures.dax                        # Standalone DAX measure library
│   ├── power_query_m.pq                        # Power Query M scripts (CSV & Oracle Database connectors)
│   └── POWERBI_BUILD_AND_PBIX_GUIDE.md         # Step-by-step instructions to save compiled .pbix in Power BI Desktop
├── src/
│   ├── config.py                               # Schema rules, thresholds, reconciliation tolerance (0.1%)
│   ├── cleaning_pipeline.py                    # Pandas cleaning, remediation, quarantine & Star Schema builder
│   ├── oracle_mirror.py                        # Local SQLite 3.50 Star Schema mirror & SQL view verifier
│   ├── analytics.py                            # KPIs, Top 10, Monthly Trend, Regional Drill-Down & Pareto
│   ├── visualizations.py                       # 300-DPI PNG chart & Star Schema ERD generator
│   ├── reporting.py                            # Multi-sheet Excel KPI workbook, JSON audits & Markdown reports
│   └── pdf_reports.py                          # Academic Project Report (7p) & Dataset Proof (2p) PDF generator
├── docs/
│   ├── problem_statement_and_kpis.md           # Business problem, KPI definitions & acceptance criteria
│   ├── star_schema_diagram.md                  # Mermaid ERD & fan-out prevention rationale
│   ├── data_quality_report.md                  # Production + Dirty-Batch QA audit & reconciliation matrix
│   ├── executive_insights.md                   # Data-backed insights & business recommendations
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

# 3. Generate both academic submission PDFs
python src/pdf_reports.py

# 4. Run automated QA & reconciliation tests
python -m unittest discover -s tests -v

# 5. Launch the interactive dashboard (mirroring Power BI KPIs, slicers & drill-down)
streamlit run app.py
```

---

## Key Business Findings

1. **Electronics & Furniture Drive 83.01% of Revenue:** `Electronics` (`₹37.64M`, `49.05%`) and `Furniture` (`₹26.06M`, `33.96%`) dominate top-line sales and profit at `32.8%` margins, led by `LED Monitor` (`₹7.86M`) and `Wireless Mouse` (`₹7.74M`).
2. **Balanced Regional Performance Led by East & West:** `East` generates `₹20.02M` (`26.09%`, `33.01%` margin, lowest `11.87%` return rate), while `West` handles the highest order volume (`1,798` orders, `₹19.76M`).
3. **Festive Q4 Seasonality Peak:** Revenue peaks in **October 2024 (`₹3.86M`, `+20.70%` MoM)** across `314` orders.
4. **Return Rate & Payment Mix:** `Cash on Delivery` (`21.21%`) and `UPI` (`20.61%`) lead checkout volume, while `880` returned transactions (`12.57%`) highlight reverse-logistics savings opportunities in `Clothing` (`13.50%`) and `Furniture` (`13.18%`).

---

## Environment Scope & Tooling Notes

- **Oracle SQL:** All 5 Oracle SQL scripts (`sql/oracle/*.sql` and `.ctl`) target **Oracle Database 19c/21c/23ai** syntax. Because no local Oracle instance is installed in this build environment, SQL Star Schema joins, `GROUP BY`, `RANK()`, `LAG()`, `SUM() OVER`, views, and reconciliation gates are executed and verified locally via `src/oracle_mirror.py` (SQLite 3.50 mirror).
- **Power BI (`.pbix`):** Because Power BI Desktop is not installed in this build environment, compiling a proprietary VertiPaq binary `.pbix` requires opening [`powerbi/SalesPerformanceDashboard.pbip`](powerbi/SalesPerformanceDashboard.pbip) in Microsoft Power BI Desktop on Windows and choosing **File → Save As → `.pbix`** (see [`powerbi/POWERBI_BUILD_AND_PBIX_GUIDE.md`](powerbi/POWERBI_BUILD_AND_PBIX_GUIDE.md)). All semantic model definitions, DAX measures, Power Query M scripts, and visuals are included, alongside the live [`app.py`](app.py) Streamlit dashboard.
