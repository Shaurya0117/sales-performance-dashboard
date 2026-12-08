# Antigravity Demo Video Prompt & Storyboard — Sales Performance Dashboard

Use the prompt below inside Antigravity / AI video walkthrough tools (or as a live screen-recording script) to generate a concise **90–120 second executive & engineering demo** of the **Sales Performance Dashboard**.

---

## Copy-Paste Video Generation Prompt (For Antigravity)

> **Title:** Sales Performance Dashboard — Retail & E-Commerce Analytics Engine
> **Duration:** 90 seconds | **Tone:** Crisp, data-driven, senior analytics engineering walkthrough
> **Visual Aesthetic:** Clean light-slate executive theme (`#F8FAFC`, `#1D4ED8` royal blue, `#0F766E` teal), split-screen IDE / SQL / live dashboard transitions, animated callout badges for `0.0122% Reconciliation <= 0.1% PASS` and `7/7 Automated QA Tests Passing`.
>
> **Scene 1 (0:00–0:15) — Business Problem & Architecture Hook:**
> Open on the title card *"Sales Performance Dashboard — Retail & E-Commerce"* transitioning into the Kimball Star Schema diagram (`outputs/figures/star_schema_diagram.png`). Highlight `FACT_SALES` (`9,993` rows) connected to 5 conformed dimensions (`DIM_DATE`, `DIM_CUSTOMER`, `DIM_PRODUCT`, `DIM_GEOGRAPHY`, `DIM_SHIP_MODE`) plus `ETL_QUARANTINE_LOG`. Callout badge: *"Surrogate keys resolve 32 SKU name collisions with zero join fan-out."*
>
> **Scene 2 (0:15–0:35) — Python Cleaning & Dirty-Data Quarantine Gate:**
> Show terminal running `python run_pipeline.py` alongside `src/cleaning_pipeline.py` and `notebooks/01_retail_sales_cleaning_and_eda.ipynb`. Display raw Kaggle Sample Superstore (`9,994` rows, `$2,297,200.86`) -> quarantining business-key duplicate `Row ID 3407` (`$281.37`) -> `9,993` clean rows (`$2,296,919.49`). Flash the Dirty-Batch QA stress-test matrix catching nulls, exact & business-key duplicates, negative revenue (`-450.00`, `(125.00)`), invalid dates (`13/45/2017`), and `Ship Date < Order Date` (`12/12` caught, `7/7` `unittest` passing).
>
> **Scene 3 (0:35–0:55) — Oracle SQL & Cross-Layer Reconciliation Proof:**
> Pan across `sql/oracle/01_ddl_star_schema.sql`, `03_analytical_queries.sql` (`RANK()`, `LAG()`, `SUM() OVER`, `ROLLUP`), and `04_views_and_reconciliation.sql`. Zoom into `VW_RECONCILIATION_AUDIT` comparing Raw CSV (`$2,297,200.86`), SQL Star Schema (`$2,296,919.49`), and Region Slicer Sum (`$2,296,919.49` — `$0.00` drift). Badge: **`0.0122% Variance <= 0.1% Tolerance -> PASS`**.
>
> **Scene 4 (0:55–1:15) — Interactive Dashboard, Slicers & Drill-Down:**
> Showcase the live dashboard (`streamlit run app.py` + `powerbi/SalesPerformanceDashboard.pbip` layout): 6 KPI cards (`$2.30M` Sales, `$286.4K` Profit, `12.47%` Margin, `5,009` Orders, `$458.56` AOV, `37,871` Units), clicking the **Region Slicer (`West` -> `East` -> `Central` -> `South`)** and **Category / Date slicers**, inspecting the **Top 10 Products** (`Canon imageCLASS 2200 Advanced Copier` at `$61.6K` / `40.9%` margin), **Monthly Trend** (Q4 peak `2017-11` at `$118.4K`), and sunburst **Region -> State -> City** drill-down.
>
> **Scene 5 (1:15–1:30) — Actionable Business Insights & Close:**
> End on `outputs/figures/04_discount_impact_and_reconciliation.png`: highlight that full-price (`0%` discount) orders yield `+29.51%` margin (`+$320,988`), whereas orders discounted `>20%` destroy `-$135,364` in net profit (`100%` loss rate above `40%`), driven by `Tables` and `Bookcases`. Closing CTA: *"Reconciled from Raw CSV to Oracle SQL to BI — ready for production decision-making."*

---

## Live Recording Checklist (If Recording Screen Manually)
1. Start Streamlit dashboard in a terminal: `streamlit run app.py`
2. Have `docs/star_schema_diagram.md`, `sql/oracle/03_analytical_queries.sql`, and `outputs/figures/` open in VS Code tabs.
3. Run `python -m unittest discover -s tests -v` live on camera to prove all 7 verification tests pass.
4. Click through **Executive Overview -> Geography & Product Drill-Down -> Discount & Margin Risk -> Cross-Layer Reconciliation & QA** tabs in the live dashboard.
