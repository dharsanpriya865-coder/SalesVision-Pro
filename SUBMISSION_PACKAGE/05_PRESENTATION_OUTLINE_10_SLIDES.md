# SalesVision Pro – 10-Slide Project Presentation Outline

---

### Slide 1: Title Slide
- **Title:** SalesVision Pro – Intelligent Retail Sales Analytics & Forecasting
- **Subtitle:** End-to-End Python Analytics, Business Intelligence & Leak-Free Time-Series Forecasting
- **Program:** Codomax AI & ML Internship – Module 02
- **Stack:** Python 3 • Pandas • NumPy • Scikit-learn • Matplotlib • Seaborn • Pytest • Google Colab

### Slide 2: Business Problem & Objectives
- Retailers track total revenue easily, yet hidden discounting, SKU losses, and regional gaps erode net profit.
- Key questions answered:
  1. Which products/sub-categories drive sales vs. losses?
  2. Which cities and regions underperform on margin?
  3. How do discounting and seasonality shape profit?
  4. Which customer cohorts are highest-value or at risk?
  5. How accurately can monthly sales be forecasted without data leakage?

### Slide 3: Dataset & Key Data Quality Findings
- **Dataset:** Sample – Superstore (`9,994` raw rows × `21` cols, `2014–2017`, `United States`, `cp1252`).
- **Real issues uncovered & cleaned:**
  - `1` exact duplicate transaction removed (`Row ID 3407`).
  - `449` East Coast ZIP codes missing leading zeros fixed (`str.zfill(5)`).
  - `273` `Product Name` cells normalized (`\xa0`, repeated spaces, edge whitespace).
  - `7` distinct split `(Order ID, Product ID)` pairs retained & flagged.
  - `1,870` valid negative-profit rows **preserved** (never dropped as errors).
- **Source ambiguities documented:** `32` colliding `Product ID`s, `57` homonymous city names across states.

### Slide 4: Modular Architecture & Engineering Safeguards
- Clean pipeline orchestrated by `main.py` (~`14.4s`): `data_loader` → `data_cleaning` → `data_preprocessing` → EDA / Sales / Product / Customer / City → Business Insights → Forecasting → Visualization.
- Safeguards: zero-division guards, `-1e-6` IEEE-754 loss tolerance, headless `Agg` Matplotlib, relative-path privacy, restricted CSV excluded via `.gitignore`.
- *Visual:* `outputs/charts/dashboards/dashboard_executive_overview.png`

### Slide 5: Executive KPI & Sales Performance
- **Total Sales:** `$2,296,919.49` | **Total Profit:** `$286,409.08` (`12.47%` margin)
- **Orders:** `5,009` | **AOV:** `$458.56` | **Units Sold:** `37,871`
- **Yearly growth:** `2014` `$484.0K` → `2015` `$470.5K` (`-2.78%`) → `2016` `$609.2K` (`+29.47%`) → `2017` `$733.2K` (`+20.36%`)
- **Peak vs Trough:** `2017-11` (`$118.4K`) vs `2014-02` (`$4.5K`).
- *Visual:* `outputs/charts/sales/monthly_sales_growth_trend.png`

### Slide 6: The Discount Cliff & Profitability Diagnosis
- `0%` discount: `$320,987.60` profit (`29.51%` margin, **`0.00%` loss rate**).
- `1%–20%` discount: `$100,785.47` profit (`11.91%` margin, `13.75%` loss rate).
- `21%–40%` discount: `-$35,805.41` profit (`-15.31%` margin, `90.20%` loss rate).
- `>40%` discount: `-$99,558.59` profit (`-77.40%` margin, **`100.00%` loss rate**).
- Spearman `ρ(Discount, Profit) = -0.5432` (2.47× stronger than Pearson `-0.2195`).
- *Visual:* `outputs/charts/business_insights/discount_cliff_profit_impact.png`

### Slide 7: Product & Category Insights
- `Technology`: `$836.2K` sales (`17.40%` margin) | `Office Supplies`: `$719.0K` (`17.04%`) | `Furniture`: `$741.7K` (**`2.49%`**).
- Net-negative sub-categories: `Tables` (`-$17,725.48`), `Bookcases` (`-$3,472.56`), `Supplies` (`-$1,189.10`).
- `304` of `1,894` distinct product pairs are net-negative; `163` high-sales/low-profit SKUs (`$655K` sales, `-$61K` profit).
- *Visual:* `outputs/charts/dashboards/dashboard_product_profitability.png`

### Slide 8: Customer RFM & Geographic Performance
- **RFM (`793` customers, snapshot `2017-12-31`):** `Champions` (`92`, `11.60%`) drive `20.83%` of sales; `126` `At Risk` customers represent `$556.5K` historical sales.
- **Cities (`604` `(City, State)` pairs):** Best `New York City, NY` (`$62.0K` profit, `24.20%`). Worst `Philadelphia, PA` (`-$13.8K`), `Houston, TX` (`-$10.2K`), `San Antonio, TX` (`-$7.3K`).
- **Regions:** `West` (`14.94%`) vs `Central` (`7.92%`, `24.04%` avg discount).
- *Visual:* `outputs/charts/dashboards/dashboard_geographic_performance.png`

### Slide 9: Chronological Forecasting Benchmark (2017 Holdout)
- Strict chronological split: `2014` initializes `lag_12` → `2015–2016` train (`24` mo) → `2017` test (`12` mo).
- Causal `shift(>=1)` features + train-only scaling prevent future leakage.
- **Results (RMSE / MAE):**
  1. `Random Forest (Lag + Calendar)`: **`$14,994.15` / `$11,990.81`**
  2. `Seasonal Naive (Lag 12)`: `$18,985.70` / `$15,467.89`
  3. `Ridge Regression`: `$19,588.04` / `$16,516.78`
  4. `3-Mo Moving Avg`: `$25,181.42` / `$18,787.40`
  5. `Naive (Last Month)`: `$28,048.46` / `$24,148.23`
- *Visual:* `outputs/charts/forecasting/monthly_sales_forecast_comparison.png`

### Slide 10: Recommendations, Testing & Conclusion
- **Top Actions:** Discount guardrails `>20%` (A/B pilot), review `Tables`/`Bookcases`/`Supplies` landed cost, city turnaround in `Philadelphia`/`Houston`/`San Antonio`, retain `At Risk` RFM cohorts, fix master SKU/city keys.
- **Verification:** `python main.py` passes cleanly (`14.4s`), `compileall` exit `0`, `35/35` Pillow-verified PNGs, `0` secrets/privacy leaks, restricted CSV excluded from Git.
- **Limitations:** Illustrative single-country US sample dataset, no COGS vs. freight split, `24` post-lag training months for forecasting.
- **Thank You / Questions**
