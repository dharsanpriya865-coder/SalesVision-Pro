# SalesVision Pro – ATS-Friendly Resume Descriptions

## Option A – Compact (3 Bullets, Best for 1-Page Resume)

**SalesVision Pro – Retail Sales Analytics & Forecasting Platform** | *Python, Pandas, NumPy, Scikit-learn, Matplotlib, Seaborn, Pytest*
- Engineered a modular end-to-end Python analytics pipeline (`12` modules, `main.py`) processing `9,994` US retail transactions (`$2.30M` sales, `$286.4K` profit) with automated `cp1252` cleaning, 5-digit ZIP preservation, exact duplicate removal, and a `737`-entry record-level audit log.
- Uncovered core profitability drivers across products, customers (RFM segmentation), and `604` `(City, State)` markets — identifying a `96.77%` loss rate (`-$135.4K` net profit) on transactions discounted `>=30%`, `3` net-negative sub-categories, and `126` At Risk high-value customers (`$556.5K` historical sales).
- Built a leak-free chronological monthly forecasting benchmark (`2015–2016` train → `2017` holdout) using causal lag/calendar features where `Random Forest` achieved RMSE `$14,994.15` (MAE `$11,990.81`), outperforming Seasonal Naive (`$18,985.70`), backed by `35` Pillow-verified PNG charts and automated `pytest` suites.

---

## Option B – Detailed Technical Bullets (Pick 3–5)

- Designed a leakage-free Scikit-learn `ColumnTransformer` preprocessing pipeline (`SimpleImputer`, `StandardScaler`, `OneHotEncoder`, `remainder="drop"`) producing `(7994, 60)` train and `(1999, 60)` test matrices fit strictly on training data.
- Prevented subtle reporting errors by resolving `57` homonymous city-name collisions across states (`(City, State, Region)` keys) and auditing `32` non-unique `Product ID` mappings (`1,894` preserved product pairs vs `1,862` IDs).
- Produced `4` consolidated 2×2 executive dashboards, `35` Pillow-verified visualizations, an executed Google Colab notebook (`25` cells), and structured risk/recommendation reports grounded strictly in verified calculations.
- Implemented automated regression testing in `pytest` covering loading, cleaning, preprocessing, leakage guards, RFM scoring, forecasting separation, Pillow PNG validation, privacy/path hygiene, and end-to-end pipeline execution.

---

## One-Line LinkedIn / GitHub Summary
> End-to-end retail sales analytics, RFM customer segmentation, business intelligence, and leak-free chronological forecasting in Python (`Pandas`, `Scikit-learn`, `Seaborn`, `Pytest`) — turning raw sales CSVs into audited insights and 35 verified visualizations.
