# Data Quality & Cross-Layer Reconciliation Report

## 1. Production Dataset Audit (`kaggle_superstore.csv`)

| Quality Metric | Value | Status / Notes |
|---|---|---|
| Raw CSV Rows | 9,994 | Kaggle Sample Superstore baseline |
| Raw Total Sales | $2,297,200.8603 | Canonical source total |
| Null Required Fields Quarantined | 0 | Mandatory PK/metric completeness check |
| Format / Range Errors Quarantined | 0 | Dates, currency parsing, discount `[0, 1]` |
| Negative / Zero Sales Quarantined | 0 | Revenue & quantity strictly `> 0` |
| Exact Row Duplicates Removed | 0 | Full-row deduplication |
| Business-Key Duplicates Removed | 1 | Duplicate `(Order ID, Product ID, Sales, Qty, Discount, Profit)` |
| Strings Standardized (Trim / Case) | 16 | Trailing whitespace stripped |
| Valid Loss-Making Rows Retained | 1,870 | Negative profit from discounting flagged (`IS_LOSS_ORDER = 1`) |
| **Clean Output Rows** | **9,993** | Loaded into `FACT_SALES` |
| **Clean Total Sales** | **$2,296,919.4883** | Exact match across Clean CSV, SQL & Dashboard |

### Quarantined Production Record(s)
| Row ID | Order ID | Product ID | Product Name | Sales | Profit | quarantine_reason |
| --- | --- | --- | --- | --- | --- | --- |
| 3407 | US-2014-150119 | FUR-CH-10002965 | Global Leather Highback Executive Chair with Pneumatic Height Adjustment, Black | 281.37 | -12.06 | BUSINESS_KEY_DUPLICATE_ROW |

---

## 2. Cross-Layer Reconciliation Gate (`<= 0.1%` Acceptance Tolerance)

| Pipeline Layer | Row Count | Total Sales ($) | Variance vs Raw Source | Gate |
|---|---:|---:|---:|---|
| 1. Raw Kaggle CSV | 9,994 | $2,297,200.8603 | 0.000000% | Baseline |
| 2. Quarantined Duplicates | 1 | $281.3720 | Excluded | Logged |
| 3. Clean Pandas CSV | 9,993 | $2,296,919.4883 | 0.012248% | PASS |
| 4. SQL Star Schema (`FACT_SALES`) | 9,993 | $2,296,919.4883 | 0.012248% | **PASS** |
| 5. Region Slicer Sum (`West+East+Central+South`) | 9,993 | $2,296,919.4883 | Drift $0.0000 | **PASS** |

---

## 3. Automated Dirty-Batch Stress Test (`data/test_fixtures/dirty_retail_test_batch.csv`)

To verify resilience beyond the clean Kaggle dataset, a deterministic 116-row corrupted batch was injected with nulls, duplicate rows, negative revenue (`-450.00`, `(125.00)`), negative quantity (`-2`), invalid calendar dates (`13/45/2017`), `Ship Date < Order Date`, unparseable currency text (`N/A_ERR`), unrecognized regions (`Atlantis`), and valid messy-format rows (`"$261.96"`, `"2017-11-08"`, `"  south  "`, missing ZIP / `"5401"`).

- **Input Rows:** 116
- **Valid Rows Retained (including 2 normalized format rows, 1 imputed ZIP `'00000'`, and 1 flagged loss row):** 104
- **Defective Rows Quarantined:** 12

| Quarantine Reason Code | Rows Caught | Action |
|---|---:|---|
| `NULL_REQUIRED_FIELD` | 3 | Quarantined |
| `NEGATIVE_OR_ZERO_SALES_OR_QTY` | 3 | Quarantined |
| `DATA_FORMAT_OR_RANGE_ERROR` | 2 | Quarantined |
| `SHIP_DATE_BEFORE_ORDER_DATE` | 1 | Quarantined |
| `INVALID_REGION` | 1 | Quarantined |
| `EXACT_DUPLICATE_ROW` | 1 | Quarantined |
| `BUSINESS_KEY_DUPLICATE_ROW` | 1 | Quarantined |

---

## 4. Star Schema Fan-Out Prevention Findings

During data profiling of `kaggle_superstore.csv`:
- **32 `Product ID` values** map to 2 distinct `Product Name` descriptions (1,862 distinct `Product ID`s vs 1,894 distinct `(Product ID, Product Name, Category, Sub-Category)` tuples).
- **1 `Postal Code`** maps to multiple cities.
- **Resolution:** Both `DIM_PRODUCT` and `DIM_GEOGRAPHY` use synthetic surrogate integer keys (`PRODUCT_KEY`, `GEO_KEY`) over composite natural keys, guaranteeing `1:N` joins with **zero fact duplication** (`9,993` clean rows = `9,993` fact rows).
