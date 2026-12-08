# Problem Statement & KPI Definitions

## 1. Business Problem Statement

A mid-market **US Retail & E-Commerce enterprise** fulfilling multi-channel orders (`Same Day`, `First Class`, `Second Class`, `Standard Class`) across four geographic regions (`West`, `East`, `Central`, `South`) and three core product divisions (`Technology`, `Furniture`, `Office Supplies`) lacks a unified, reconciled source of truth across raw transaction exports, its Oracle enterprise data warehouse, and executive Power BI reporting.

Key operational pain points:
1. **Unreconciled Revenue Numbers:** Raw order extracts contain duplicate business-key records, whitespace/formatting drift, and unflagged loss-making orders, creating mismatches between CSV exports, SQL reports, and BI dashboards.
2. **Hidden Margin Erosion:** High-discount promotional orders (`>20%` discount) and specific sub-categories (`Tables`, `Bookcases`, `Supplies`) erode net profitability even as top-line revenue grows.
3. **Lack of Interactive Drill-Down:** Leadership cannot dynamically slice revenue, profit margin, and fulfillment SLAs across `Region -> State -> City`, `Category -> Sub-Category -> Product`, and `Year -> Quarter -> Month`.

### Objective
Design and deliver an automated, reconciled **Sales Performance Dashboard** pipeline spanning:
- **Python (`pandas`) ETL & Quarantine Gate:** Standardized cleaning, multi-format parsing, duplicate/negative/null quarantine, and Kimball Star Schema generation.
- **Oracle SQL Data Warehouse:** Production DDL (`STG_SUPERSTORE_RAW`, 5 dimensions, `FACT_SALES`, `ETL_QUARANTINE_LOG`), SQL*Loader control, analytical window-function queries, and reconciliation views.
- **Power BI (`.pbip`) & Streamlit Mirror:** Executive KPI scorecard (`6` KPIs, `5` slicers, Top 10 Products, Monthly Trend, and interactive drill-down) verified to match source revenue within **`<= 0.1%`**.

---

## 2. Industry-Grade KPI Definitions

| # | KPI Name | Business Definition | Formula (Grain = Order Line) | Target / Guardrail |
|---|---|---|---|---|
| 1 | **Total Sales (Gross Revenue)** | Total recognized order revenue across valid transactions (`Sales > 0`) | `SUM(fact_sales[sales])` | Reconciles within `<= 0.1%` of raw CSV |
| 2 | **Total Profit** | Net operating profit after product cost and applied discounts | `SUM(fact_sales[profit])` | Positive net growth YoY |
| 3 | **Profit Margin %** | Share of revenue converted into net profit | `SUM(fact_sales[profit]) / SUM(fact_sales[sales])` | `>= 12.5%` portfolio target |
| 4 | **Total Orders** | Count of unique customer purchase orders | `DISTINCTCOUNT(fact_sales[order_id])` | Track order velocity by month/region |
| 5 | **Average Order Value (AOV)** | Average revenue generated per unique checkout order | `Total Sales / Total Orders` | `>= $450.00` benchmark |
| 6 | **Total Units Sold** | Aggregate physical item quantity shipped across orders | `SUM(fact_sales[quantity])` | Monitor Q4 peak capacity |
| 7 | **Loss-Making Order Rate %** | Percentage of line items closing with `Profit < 0` | `COUNT(Profit < 0) / COUNTROWS(fact_sales)` | `< 15.0%` (currently 18.71% — flag for pricing review) |
| 8 | **Sales MoM % & YoY %** | Month-over-Month and Year-over-Year revenue growth rate | `(Sales_t - Sales_{t-1}) / Sales_{t-1}` | Sustained positive YoY expansion |

---

## 3. Measurable Acceptance Criteria Matrix

| Acceptance Criterion | Verification Method | Verified Result |
|---|---|---|
| Top 10 products & monthly trend correct | Exact parity between Python `pandas` and SQL `RANK()` / `LAG()` views | Verified (`10/10` exact name match, `48/48` months match) |
| Total sales matches source within `0.1%` | Automated reconciliation across Raw CSV -> Clean CSV -> SQL Star Schema -> Dashboard | Verified (`0.0122%` vs Raw; `0.0000%` SQL vs BI drift) |
| At least 5 KPIs & 3 slicers | 6 primary KPI cards + 5 slicers (`Region`, `Category`, `Segment`, `Ship Mode`, `Date Range`) | Verified |
| Key test cases handled | Nulls, duplicate rows, negative revenue/qty, date/currency format errors, region slicer sum | Verified via automated `pytest` suite & QA stress batch |
