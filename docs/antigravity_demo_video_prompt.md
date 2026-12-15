# Antigravity Demo Video Prompt & Storyboard — Sales Performance Dashboard

Use the prompt below inside Antigravity / AI video walkthrough tools to generate a concise **90-second executive & engineering demo** of the **Sales Performance Dashboard** built on the college retail dataset (`retail_customer_sales_dataset.csv`).

---

## Copy-Paste Video Generation Prompt (For Antigravity)

> **Title:** Sales Performance Dashboard — Retail & E-Commerce Analytics Engine
> **Duration:** 90 seconds | **Tone:** Crisp, data-driven, senior analytics engineering walkthrough
> **Visual Aesthetic:** Clean light-slate executive theme (`#F8FAFC`, `#1D4ED8` royal blue, `#0F766E` teal), split-screen IDE / SQL / live dashboard transitions, animated badges for `0.0000% Drift <= 0.1% PASS` and `7/7 Automated QA Tests Passing`.
>
> **Scene 1 (0:00–0:15) — Business Problem & Kimball Star Schema:**
> Open on *"Sales Performance Dashboard — Retail & E-Commerce"* transitioning to `outputs/figures/star_schema_diagram.png`. Highlight `FACT_SALES` (`7,000` deduplicated transactions) linked to `DIM_DATE` (`741`), `DIM_CUSTOMER` (`1,576`), `DIM_PRODUCT` (`25`), `DIM_GEOGRAPHY` (`48` Indian cities across 16 states & 4 regions), and `DIM_CHANNEL_SEGMENT` (`45`) plus `ETL_QUARANTINE_LOG` (`84`). Callout: *"Separating Segment into DIM_CHANNEL_SEGMENT prevents fan-out across 1,296 multi-segment buyers."*
>
> **Scene 2 (0:15–0:35) — Python Cleaning, Remediation & Dirty-Data Quarantine Gate:**
> Show `python run_pipeline.py`, `src/cleaning_pipeline.py`, and `notebooks/01_retail_sales_cleaning_and_eda.ipynb`. Display raw `retail_customer_sales_dataset.csv` (`7,084` rows) -> quarantining `84` duplicates (`61` exact + `23` format-variant duplicates totaling `₹788,081.82`), standardizing `483` non-ISO dates and `426` region/gender typos (`Sth`/`Nort`/`M`/`F`), recovering `76` corrupted/null discounts (`0.00` residual), remediating `120` delivery anomalies, and imputing age/income/ratings -> `7,000` clean records (`₹76,731,189.27`). Flash the 114-row Dirty QA stress test passing `7/7` `unittest` checks.
>
> **Scene 3 (0:35–0:55) — Oracle SQL & Cross-Layer Reconciliation Proof:**
> Pan across `sql/oracle/01_ddl_star_schema.sql`, `03_analytical_queries.sql` (`RANK()`, `LAG()`, `SUM() OVER`, `ROLLUP`), and `04_views_and_reconciliation.sql`. Zoom into `VW_RECONCILIATION_AUDIT` comparing Deduplicated Source (`₹76,731,189.27`), `FACT_SALES` (`₹76,731,189.27`), and Region Slicer Sum (`₹76,731,189.27` — `₹0.00` drift).
>
> **Scene 4 (0:55–1:15) — Interactive Dashboard, Slicers & Drill-Down:**
> Showcase `streamlit run app.py` + `powerbi/SalesPerformanceDashboard.pbip`: 6 KPI cards (`₹76.73M` Sales, `₹25.13M` Profit, `32.75%` Margin, `7,000` Orders, `₹10,961.60` AOV, `21,068` Units), clicking the **Region Slicer (`East`, `West`, `South`, `North`)**, **Category**, **Segment**, and **Payment Method** slicers, inspecting the **Top 10 Products** (`LED Monitor` #1 at `₹7.86M`), **Monthly Trend** (Oct 2024 festive peak `₹3.86M`), and sunburst `Region -> State -> City` drill-down.
>
> **Scene 5 (1:15–1:30) — Actionable Business Insights & Close:**
> Highlight that `Electronics` + `Furniture` drive `83.01%` of revenue (`₹63.70M`), `COD` (`21.2%`) and `UPI` (`20.6%`) lead payments, and addressing the `12.57%` return rate (`880` returned orders) protects profit margins. Closing CTA: *"Reconciled from Raw CSV to Oracle SQL to BI — ready for production."*
