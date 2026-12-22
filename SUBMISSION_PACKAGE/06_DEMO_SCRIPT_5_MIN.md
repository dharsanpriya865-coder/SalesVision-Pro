# SalesVision Pro – 5-Minute Demonstration Script

**Target Duration:** 5 minutes (~600–650 spoken words)  
**Pre-Demo Setup:** Open terminal in `SalesVision_Pro`, open `dashboard_executive_overview.png`, `discount_cliff_profit_impact.png`, `monthly_sales_forecast_comparison.png`, and `notebooks/SalesVision_Analysis.ipynb`.

---

### [0:00 – 0:45] Opening & Problem Statement
> "Hello, I'm presenting **SalesVision Pro**, an end-to-end retail sales analytics, business intelligence, and forecasting system built in Python for Module 02 of the Codomax AI & ML Internship. Retailers often celebrate total revenue while quietly losing margin through deep discounts, loss-making SKUs, and regional pricing gaps. SalesVision Pro transforms raw US retail transaction CSVs into audited insights, executive dashboards, and leak-free sales forecasts."

### [0:45 – 1:30] Architecture & Data Quality Rigor
> "The project uses a clean modular architecture inside `src/` orchestrated by `main.py`. Before any chart is drawn, our cleaning pipeline audits the raw `9,994`-row `cp1252` dataset, logs `737` record-level actions, removes `1` exact duplicate transaction, restores leading zeros on `449` East Coast ZIP codes, normalizes non-breaking spaces in `Product Name`, and intentionally preserves `1,870` valid negative-profit rows because they represent real losses."

*(Point to `data_cleaning_report.txt` and `data_cleaning_audit.csv`.)*

> "I also caught two classic dataset pitfalls: `57` city names repeat across states—like Springfield and Columbia—so cities are always grouped by `(City, State)`. And `32` Product IDs map to multiple names, so products are preserved by `(Product ID, Product Name)` rather than merged silently."

### [1:30 – 2:45] Key Business Insights & Dashboards
*(Show `dashboard_executive_overview.png` and `discount_cliff_profit_impact.png`.)*

> "Across `5,009` unique orders, total sales are **\$2.30 million** with **\$286.4 thousand** in profit—a **12.47%** revenue-weighted margin and an order-level AOV of **\$458.56**. The standout finding is the **discount cliff**: orders with **0% discount** earn a **29.51% margin** with zero losses. Once discounts reach **30% or more**, **96.77%** of transactions lose money, totaling **-\$135.4 thousand** in net losses.
>
> At the category level, `Technology` (`17.4%`) and `Office Supplies` (`17.0%`) drive profit, while `Furniture` lags at just **2.49%**, pulled down by `Tables` (`-\$17.7K`). Geographically, `New York City, New York` leads with **\$62K** profit, whereas `Philadelphia, Pennsylvania` (`-\$13.8K`) and `Houston, Texas` (`-\$10.2K`) lead losses."

### [2:45 – 3:30] Customer RFM & Recommendations
*(Show `dashboard_customer_rfm.png`.)*

> "Using descriptive quintile RFM segmentation on `793` customers up to `2017-12-31`, `92` Champions generate **20.8%** of revenue, while `126` At Risk high-value or high-frequency customers represent **\$556.5K** in historical sales. My Phase 11 report translates these findings into `7` prioritized recommendations—starting with discount approval guardrails above 20% piloted via A/B tests, not assumed 100% recoverable."

### [3:30 – 4:15] Leak-Free Chronological Forecasting
*(Show `monthly_sales_forecast_comparison.png`.)*

> "For forecasting, I strictly avoided random train/test splitting. The first 12 months initialize `lag_12`, models train chronologically on `2015–2016`, and evaluate on the future `2017` holdout using strictly causal `shift(>=1)` features. `Random Forest` achieved the best error at **\$14,994 RMSE** (**\$11,991 MAE**), beating the `Seasonal Naive` baseline (**\$18,986 RMSE**)—while transparently noting the small 24-month training window."

### [4:15 – 5:00] Live Verification & Wrap-Up
*(Run `python main.py` or show recent `pytest` output.)*

> "The entire pipeline runs end-to-end in about **14 seconds**, produces **35 Pillow-verified PNG charts**, includes a fully executed Colab-compatible notebook, passes every automated `pytest` check, keeps the raw dataset checksum untouched, and excludes restricted dataset CSVs from Git. Thank you—I'm happy to take questions."
