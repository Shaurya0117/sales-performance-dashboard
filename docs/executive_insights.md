# Executive Insights Summary — Retail & E-Commerce Sales Performance

## Headline Performance Scorecard (2014–2017)
- **Total Revenue:** $2,296,919.49 across **5,009 orders** (9,993 verified line items, 37,871 units sold).
- **Total Net Profit & Margin:** **$286,409.08** (**12.47%** overall profit margin; Average Order Value **$458.56**).
- **Year-over-Year Momentum:** Final full-year sales expanded **+20.36%** YoY, peaking in **2017-11** at **$118,447.82**.
- **Loss Exposure:** **1,870 order lines (18.71%)** closed with negative profit.

---

## Key Analytical Findings

### 1. Regional Performance & Margin Spread
| Region | Orders | Total_Sales | Total_Profit | Profit_Margin_Pct | Revenue_Share_Pct |
| --- | --- | --- | --- | --- | --- |
| West | 1611 | 725,457.82 | 108,418.45 | 14.94 | 31.58 |
| East | 1401 | 678,499.87 | 91,534.84 | 13.49 | 29.54 |
| Central | 1175 | 501,239.89 | 39,706.36 | 7.92 | 21.82 |
| South | 822 | 391,721.90 | 46,749.43 | 11.93 | 17.05 |

- **Top Revenue & Margin Leader:** **West** drives **$725,457.82** (31.58% of revenue) at a **14.94%** margin.
- **Margin Lag:** **Central** trails at **7.92%** profit margin despite generating $501,239.89, driven heavily by deep discounting in Furniture and Office Supplies.

### 2. Discounting Beyond 20% Is the #1 Profit Killer
| Discount_Band | Line_Items | Total_Sales | Total_Profit | Loss_Lines | Profit_Margin_Pct | Loss_Rate_Pct |
| --- | --- | --- | --- | --- | --- | --- |
| 0% (Full Price) | 4798 | 1,087,908.47 | 320,987.60 | 0 | 29.51 | 0.00 |
| 1% - 20% (Standard) | 3803 | 846,522.24 | 100,785.47 | 523 | 11.91 | 13.75 |
| 21% - 40% (Promo) | 459 | 233,856.53 | -35,805.41 | 414 | -15.31 | 90.20 |
| > 40% (Clearance) | 933 | 128,632.25 | -99,558.59 | 933 | -77.40 | 100.00 |

- **Full-price orders (0% discount)** generate **$320,987.60** at a **+29.51%** margin with **0.00% loss rate**.
- **Orders discounted >20%** (`21%-40%` and `>40%`) represent **1,392 lines** (`$362,488.78` revenue) yet destroy **-$135,364.00** in net profit. Specifically, **100% of orders discounted >40% lose money** (-77.40% margin).

### 3. Net-Loss Sub-Categories Require Pricing Guardrails
  - **Tables (Furniture)**: $206,965.53 sales, **-$17,725.48 net loss** (`-8.56%` margin, avg discount `26.1%`, 203 loss lines).
  - **Bookcases (Furniture)**: $114,880.00 sales, **-$3,472.56 net loss** (`-3.02%` margin, avg discount `21.1%`, 109 loss lines).
  - **Supplies (Office Supplies)**: $46,673.54 sales, **-$1,189.10 net loss** (`-2.55%` margin, avg discount `7.7%`, 33 loss lines).

### 4. Top 10 Products & Pareto (80/20) Concentration
- **Catalog Pareto Ratio:** **420 of 1850 products (22.7%)** generate **80% of total revenue** (top 20% of catalog delivers **76.84%**).
- **#1 Revenue Driver:** `Canon imageCLASS 2200 Advanced Copier` generated **$61,599.82** and **$25,199.93** profit (**40.91%** margin).

| Rank | Product Name | Category | Total_Sales | Total_Profit | Profit_Margin_Pct |
| --- | --- | --- | --- | --- | --- |
| 1 | Canon imageCLASS 2200 Advanced Copier | Technology | 61,599.82 | 25,199.93 | 40.91 |
| 2 | Fellowes PB500 Electric Punch Plastic Comb Binding Machine with Manual Bind | Office Supplies | 27,453.38 | 7,753.04 | 28.24 |
| 3 | Cisco TelePresence System EX90 Videoconferencing Unit | Technology | 22,638.48 | -1,811.08 | -8.00 |
| 4 | HON 5400 Series Task Chairs for Big and Tall | Furniture | 21,870.58 | 0.00 | 0.00 |
| 5 | GBC DocuBind TL300 Electric Binding System | Office Supplies | 19,823.48 | 2,233.51 | 11.27 |
| 6 | GBC Ibimaster 500 Manual ProClick Binding System | Office Supplies | 19,024.50 | 760.98 | 4.00 |
| 7 | Hewlett Packard LaserJet 3310 Copier | Technology | 18,839.69 | 6,983.88 | 37.07 |
| 8 | HP Designjet T520 Inkjet Large Format Printer - 24" Color | Technology | 18,374.90 | 4,094.98 | 22.29 |
| 9 | GBC DocuBind P400 Electric Binding System | Office Supplies | 17,965.07 | -1,878.17 | -10.45 |
| 10 | High Speed Automatic Electric Letter Opener | Office Supplies | 17,030.31 | -262.00 | -1.54 |

---

## Actionable Business Recommendations
1. **Cap Routine Promotional Discounts at 20%:** Require VP/Finance approval for any discount >20% on `Tables`, `Bookcases`, and `Supplies`. Eliminating or repricing just the `>40%` clearance tier protects nearly **$100K in profit leakage**.
2. **Replicate West Region Copiers/Tech Playbook in Central:** Prioritize high-margin Technology (`Copiers`, `Accessories`, `Phones`) bundles in Central and South regions where margin lags.
3. **Protect Stock Availability Before Q4 Peaks:** November–December consistently marks the annual revenue surge (peaking at **$118,447.82** in `2017-11`); pre-stage inventory for the Top 10 high-velocity copiers, binders, and enterprise telecom SKUs.
4. **Enforce Automated ETL Quarantine Gates:** Maintain the Star Schema business-key deduplication & negative-revenue check (`<= 0.1%` reconciliation tolerance) across CSV, Oracle SQL, and Power BI refresh jobs.
