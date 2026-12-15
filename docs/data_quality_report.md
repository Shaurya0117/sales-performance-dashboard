# Data Quality & Cross-Layer Reconciliation Report

## 1. Production Dataset Audit (`retail_customer_sales_dataset.csv`)

| Quality Metric | Value | Remediation / Audit Action |
|---|---|---|
| Raw CSV Rows | 7,084 | College-provided retail & customer dataset |
| Raw Un-Deduplicated Sales | ₹77,519,271.09 | Includes 84 duplicate rows (₹788,081.82) |
| **Duplicate Rows Quarantined** | **84** | 61 exact duplicates + 23 format-variant duplicates (same `Transaction_ID`) |
| Strings Standardized (Case / Typos) | 426 | Normalized `Sth`→`South`, `Nort`→`North`, `M/F/male`→`Male/Female`, casing |
| Non-ISO Dates Parsed | 952 | 483 `Order_Date` + 469 `Delivery_Date` (`DD-Mon-YYYY`, `DD/MM/YYYY`, `MM-DD-YYYY`) |
| Discounts Recovered (Null / `<0` / `>1`) | 76 | 71 nulls + 6 invalid (`-0.2`..`2.0`) recovered via `1 - Sales/(Qty*Unit_Price)` (`0.00` residual) |
| Delivery Dates Remediated | 120 | 106 null + 14 `Delivery < Order` on unique rows imputed via `Delivery_Mode` SLA & flagged |
| Age Outliers/Nulls Remediated | 146 | Out-of-range (`-12`, `-5`, `-1`, `150`, `180`, `999`) & nulls imputed via Segment median |
| Missing Income Imputed | 245 | Imputed via `Customer_Segment` median |
| Missing Rating / Satisfaction Imputed | 585 | Imputed cleanly without dropping valid revenue |
| **Clean Output Rows (`FACT_SALES`)** | **7,000** | **100% unique `Transaction_ID` (`TXN200001`..`TXN207000`)** |
| **Clean Total Sales** | **₹76,731,189.27** | **Exact match across Clean CSV, SQL Star Schema & Dashboard** |

### Sample Quarantined Duplicate Transactions (First 10 of 84)
| Transaction_ID | Customer_ID | Order_Date | Region | Product | Sales | quarantine_reason |
| --- | --- | --- | --- | --- | --- | --- |
| TXN202608 | CUST10184 | 2023-02-09 00:00:00 | East | USB-C Hub | 35,590.87 | EXACT_DUPLICATE_ROW |
| TXN200835 | CUST10271 | 2024-08-22 00:00:00 | South | Bluetooth Speaker | 6,725.25 | EXACT_DUPLICATE_ROW |
| TXN205342 | CUST11294 | 2023-09-04 00:00:00 | South | Formal Shirt | 1,552.81 | EXACT_DUPLICATE_ROW |
| TXN203048 | CUST10017 | 2023-11-15 00:00:00 | West | Laptop Stand | 23,393.65 | EXACT_DUPLICATE_ROW |
| TXN204970 | CUST11582 | 2023-01-09 00:00:00 | East | Printer Ink Cartridge | 1,048.70 | EXACT_DUPLICATE_ROW |
| TXN200162 | CUST10126 | 2024-07-22 00:00:00 | South | A4 Paper Ream | 3,938.61 | EXACT_DUPLICATE_ROW |
| TXN205083 | CUST11245 | 2024-04-28 00:00:00 | East | LED Monitor | 5,788.00 | EXACT_DUPLICATE_ROW |
| TXN203648 | CUST10989 | 2023-05-15 00:00:00 | South | Running Shoes | 2,416.14 | EXACT_DUPLICATE_ROW |
| TXN206057 | CUST10546 | 2024-08-22 00:00:00 | North | LED Monitor | 11,040.23 | EXACT_DUPLICATE_ROW |
| TXN205465 | CUST11191 | 2023-01-31 00:00:00 | North | Honey Jar | 2,509.70 | EXACT_DUPLICATE_ROW |

---

## 2. Cross-Layer Reconciliation Gate (`<= 0.1%` Acceptance Tolerance)

| Pipeline Layer | Row Count | Total Sales (₹) | Variance / Drift | Gate |
|---|---:|---:|---:|---|
| 1. Raw CSV (Includes 84 Duplicates) | 7,084 | ₹77,519,271.09 | Gross input | Baseline |
| 2. Quarantined Duplicate Rows | 84 | ₹788,081.82 | Isolated to `ETL_QUARANTINE_LOG` | Logged |
| 3. Deduplicated Source Benchmark | 7,000 | ₹76,731,189.27 | Gross Residual: ₹0.0000 | Verified |
| 4. Clean Pandas CSV & SQL `FACT_SALES` | 7,000 | ₹76,731,189.27 | 0.000000% | **PASS** |
| 5. Region Slicer Sum (`East+West+South+North`) | 7,000 | ₹76,731,189.27 | Drift: ₹0.0000 | **PASS** |

---

## 3. Automated Dirty-Batch Stress Test (`data/test_fixtures/dirty_retail_test_batch.csv`)

A deterministic 114-row corrupted batch injected additional nulls, negative amounts (`-450.00`, `(125.00)`, `Qty = -2`), impossible calendar dates (`31-02-2024`), unparseable sales (`BAD_NUM`), unrecognized regions (`Atlantis`), and currency formatting (`"₹1,811.40"`):

- **Input Rows:** 114 | **Valid Rows Retained (normalized & remediated):** 103 | **Defective Rows Quarantined:** 11

| Quarantine Reason Code | Rows Caught | Action |
|---|---:|---|
| `NULL_REQUIRED_FIELD` | 3 | Quarantined |
| `NEGATIVE_OR_ZERO_SALES_OR_QTY` | 3 | Quarantined |
| `DATA_FORMAT_OR_RANGE_ERROR` | 2 | Quarantined |
| `EXACT_DUPLICATE_ROW` | 2 | Quarantined |
| `INVALID_DOMAIN_VALUE` | 1 | Quarantined |
