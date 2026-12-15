# Problem Statement & KPI Definitions

## 1. Business Problem Statement

An omnichannel **Indian Retail & E-Commerce enterprise** serving **1,576 active customers** across **4 geographic territories** (`East`, `West`, `South`, `North`; 16 states, 48 cities), **5 merchandise divisions** (`Electronics`, `Furniture`, `Clothing`, `Grocery`, `Office Supplies`), **3 customer segments** (`Consumer`, `Corporate`, `Home Office`), **5 payment methods** (`Cash on Delivery`, `UPI`, `Debit Card`, `Credit Card`, `Net Banking`), and **3 delivery modes** (`Standard`, `Express`, `Same-Day`) lacks a unified, reconciled source of truth across raw transaction exports, Oracle SQL reporting, and executive Power BI dashboards.

Key operational pain points:
1. **Dirty Transactional Data Hazards:** The raw export (`retail_customer_sales_dataset.csv`, 7,084 rows) contains 84 duplicate transactions (`61` exact + `23` format-variant duplicates totaling `₹788,081.82`), mixed date formats (`YYYY-MM-DD`, `DD-Mon-YYYY`, `DD/MM/YYYY`, `MM-DD-YYYY`), region/gender typos (`Sth`, `Nort`, `M`, `F`), missing/corrupted discounts (`-0.2`..`2.0`), out-of-range customer ages (`-12`..`999`), and inverted delivery dates (`Delivery_Date < Order_Date`).
2. **Customer Segment Modeling Collisions:** `1,296` customers transact across multiple `Customer_Segment` tiers, which causes join fan-out if modeled inside `DIM_CUSTOMER` keyed on `Customer_ID`.
3. **Lack of Return & Payment Visibility:** Without interactive drill-down, leadership cannot measure return exposure (`12.57%` return rate) or payment/category profitability across regions.

---

## 2. Industry-Grade KPI Definitions

| # | KPI Name | Business Definition | Formula (Grain = Unique Transaction) | Verified Value |
|---|---|---|---|---|
| 1 | **Total Net Sales** | Recognized transaction revenue after discount (`Sales > 0`) | `SUM(fact_sales[sales])` | **₹76,731,189.27** |
| 2 | **Total Profit** | Net operating profit (`Sales - Cost`) | `SUM(fact_sales[profit])` | **₹25,127,882.66** |
| 3 | **Gross Profit Margin %** | Percentage of net sales converted to profit | `Total Profit / Total Sales` | **32.75%** |
| 4 | **Total Orders** | Count of deduplicated unique transactions | `DISTINCTCOUNT(fact_sales[transaction_id])` | **7,000** |
| 5 | **Average Order Value (AOV)** | Average net revenue per unique order | `Total Sales / Total Orders` | **₹10,961.60** |
| 6 | **Total Units Sold** | Aggregate physical units shipped | `SUM(fact_sales[quantity])` | **21,068** |
| 7 | **Return Rate %** | Percentage of transactions flagged `Returned = Yes` | `COUNT(Is_Returned = 1) / Total Orders` | **12.57% (880 orders)** |
| 8 | **Sales MoM % & Running YTD** | Month-over-Month growth & cumulative calendar YTD | `(Sales_t - Sales_{t-1}) / Sales_{t-1}` | **Peak: 2024-10 (₹3.86M)** |

---

## 3. Measurable Acceptance Criteria Matrix

| Criterion | Verification Method | Verified Result |
|---|---|---|
| Top 10 products & monthly trend correct | Exact parity between Python `pandas` and SQL `RANK()` / `LAG()` views | Verified (`10/10` Top Products & `24/24` months match) |
| Total sales matches source within `0.1%` | Automated reconciliation across Deduplicated Source -> Clean CSV -> SQL -> BI | Verified (`0.000000%` drift; `₹0.00` accounting residual) |
| At least 5 KPIs & 3 slicers | 6 primary KPI cards + 5 slicers (`Region`, `Category`, `Segment`, `Payment Method`, `Date Range`) | Verified |
| Key test cases handled | Nulls, duplicates, negative amounts, date/currency format errors, region slicer sum | Verified via automated `unittest` suite |
