# SalesVision Pro – Final Project Report

**Project Title:** SalesVision Pro – Intelligent Retail Sales Analytics & Forecasting Platform  
**Domain:** AI, Data Analytics, Business Intelligence & Time-Series Forecasting  
**Program:** Codomax – AI & ML Internship (Module 02: Sales Data Analysis Using Python)  
**Report Date:** 2026-12-22

---

## 1. Executive Summary

SalesVision Pro transforms raw US retail sales CSV transactions (`Sample_Superstore.csv`, `9,994` rows × `21` columns, `2014-01-03` to `2017-12-30`) into an audited, reproducible analytics, visualization, business-intelligence, and chronological forecasting platform. Built strictly with Python 3, Pandas, NumPy, Scikit-learn, Matplotlib, Seaborn, Pillow, and Pytest, the project delivers:

- **Total Sales:** `$2,296,919.49` | **Total Profit:** `$286,409.08` | **Revenue-Weighted Margin:** `12.47%`
- **Unique Orders:** `5,009` | **Average Order Value (AOV):** `$458.56` | **Units Sold:** `37,871`
- **Unique Customers:** `793` (`781` repeat, `98.49%`) | **Unique `(City, State)` Pairs:** `604`
- **Primary Profit Driver & Risk:** `0%` discount orders yield **`29.51%` margin (`0.00%` loss rate)**; `Discount >= 30%` covers `1,392` line items with a **`96.77%` loss rate** and **`-$135,364.00`** net profit.
- **Forecasting (Strict 2017 Holdout):** `Random Forest (Lag + Calendar)` achieved the lowest error (**MAE `$11,990.81`**, **RMSE `$14,994.15`**), outperforming `Seasonal Naive (Lag 12)` (**RMSE `$18,985.70`**) and `Ridge Regression` (**RMSE `$19,588.04`**).
- **Engineering Quality:** Modular `src/` package (`12` modules), `35/35` Pillow-verified PNG charts (including `4` executive dashboards), executed Colab-compatible notebook (`25` cells, `12` code cells), `0` privacy/secret leaks, and automated `pytest` validation.

---

## 2. Dataset Description & Limitations

- **Source:** Tableau Software's public *Sample – Superstore* benchmark CSV (`cp1252` encoding, `2,287,806` bytes, SHA-256 `58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97`).
- **License & Redistribution:** Proprietary educational sample data (no formal OSS license). Kept locally in `data/raw/Sample_Superstore.csv` and **excluded from Git and `SUBMISSION_PACKAGE/`** via `.gitignore`.
- **Key Limitations:** Single country (`United States`); illustrative sample data rather than a live merchant log; no separate COGS vs. freight cost breakdown; `32` colliding `Product ID`s / `16` shared `Product Name`s; `57` homonymous city names across states.

---

## 3. Data Cleaning & Preprocessing Summary

- **Cleaning (`src/data_cleaning.py`):** `9,994` → `9,993` rows. Removed `1` exact duplicate (`Row ID 3407`, `US-2014-150119`, `Sales = $281.3720`, `Profit = -$12.0588`). Modified `712` kept rows (`449` Postal Codes zero-padded to 5 digits; `273` `Product Name` cells normalized for `\xa0`, repeated spaces, and edge whitespace). Flagged `14` rows (`7` split `(Order ID, Product ID)` pairs retained). Preserved `1,870` valid negative-profit rows. Total audit entries: `737`.
- **Preprocessing (`src/data_preprocessing.py`):** Added `7` features (`Order Year`, `Order Month`, `Month Number`, `Quarter`, `Day`, `Day of Week`, `Shipping Days`) → `9,993 × 28` (`0` missing values). Built a leakage-free Scikit-learn `ColumnTransformer` (`(7994, 60)` train / `(1999, 60)` test, `6` scaled numeric + `54` one-hot categorical, `remainder="drop"`, fit strictly on train).

---

## 4. Exploratory & Performance Analysis Highlights

- **Correlations:** `Sales` vs `Profit` (`Pearson r = 0.4791`, `Spearman ρ = 0.5187`); `Discount` vs `Profit` (`Pearson r = -0.2195`, **`Spearman ρ = -0.5432`**).
- **Yearly Revenue:** `2014`: `$483,966.13` → `2015`: `$470,532.51` (`-2.78%`) → `2016`: `$609,205.60` (`+29.47%`) → `2017`: `$733,215.26` (`+20.36%`).
- **Peak / Trough Months:** `2017-11` (`$118,447.82`) vs `2014-02` (`$4,519.89`).
- **Categories:** `Technology` `$836,154.03` (`17.40%` margin), `Office Supplies` `$719,047.03` (`17.04%`), `Furniture` `$741,718.42` (`2.49%`).
- **Worst Sub-Categories:** `Tables` (`-$17,725.48`), `Bookcases` (`-$3,472.56`), `Supplies` (`-$1,189.10`).
- **Cities & Regions:** Best region `West` (`14.94%`), lowest margin `Central` (`7.92%`, `24.04%` avg discount). Top city `New York City, New York` (`$256,368.16` sales, `$62,036.98` profit); worst city `Philadelphia, Pennsylvania` (`-$13,837.77`). `138` of `604` cities are net-negative (`-$104,900.34`).
- **Customer RFM (Snapshot `2017-12-31`):** `Champions` (`92` customers, `11.60%`) generate `20.83%` of sales (`$478,518.79`). `126` customers in `At Risk` cohorts represent `$556,527.14` in historical sales.

---

## 5. Forecasting & Visualization Deliverables

- **Forecasting (`src/forecasting.py`):** Chronological 2015–2016 train → 2017 holdout, causal `shift(>=1)` lag/rolling features, `5` models compared on MAE and RMSE. Full details in [MODEL_EVALUATION_REPORT.md](MODEL_EVALUATION_REPORT.md).
- **Visualizations (`src/visualization.py`):** `35/35` Pillow-verified PNGs across `8` folders (`eda`, `sales`, `products`, `customers`, `cities`, `business_insights`, `forecasting`, `dashboards`), cataloged in `outputs/reports/visualization_catalog.csv`.

---

## 6. Architecture, Verification & Next Steps

- Run end-to-end with `python main.py` (~`14.4s`).
- See [TECHNICAL_DOCUMENTATION.md](TECHNICAL_DOCUMENTATION.md), [INSTALLATION_GUIDE.md](INSTALLATION_GUIDE.md), [USER_GUIDE.md](USER_GUIDE.md), [FINAL_RISK_REGISTER.md](FINAL_RISK_REGISTER.md), and [outputs/reports/FINAL_TEST_REPORT.md](outputs/reports/FINAL_TEST_REPORT.md).
- Local Git is initialized with restricted CSVs excluded. Publishing to GitHub (Phase 17) awaits explicit user approval.
