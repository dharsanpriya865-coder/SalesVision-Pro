# SalesVision Pro – Phase Progress Log (Authoritative)

**Last Updated:** 2026-12-22

This table is the **single authoritative phase map** for SalesVision Pro (reconciling earlier 16/18-phase numbering drafts).

| Phase | Milestone | Module / Deliverable | Status | Verification Evidence |
| :---: | :--- | :--- | :---: | :--- |
| 01 | Project Architecture | Folder tree, config, `.gitignore`, `requirements.txt` | Completed | Verified tree & notebook schema |
| 02 | Dataset Research & Collection | `data/DATASET_INFO.md`, local `data/raw/Sample_Superstore.csv` (gitignored) | Completed | `9,994 × 21`, `cp1252`, SHA-256 verified |
| 03 | Data Loading & Understanding | `src/data_loader.py` | Completed | 5 reports (relative paths), `18` tests passed |
| 04 | Data Cleaning & Audit | `src/data_cleaning.py` | Completed | `9,993 × 21`, `737` audit entries, `15` tests passed |
| 05 | Data Preprocessing & ML Pipeline | `src/data_preprocessing.py` | Completed | `9,993 × 28`, `(7994, 60)`/`(1999, 60)`, `9` tests passed |
| 06 | Exploratory Data Analysis (EDA) | `src/exploratory_analysis.py` | Completed | `6` PNGs, `5` reports, `8` tests passed |
| 07 | Sales Analysis | `src/sales_analysis.py` | Completed | `5` PNGs, `11` reports, `6` tests passed |
| 08 | Product Analysis | `src/product_analysis.py` | Completed | `5` PNGs, `12` reports (`RA-02a` fixed), `5` tests passed |
| 09 | Customer Analysis & RFM | `src/customer_analysis.py` | Completed | `5` PNGs, `7` reports, `6` tests passed |
| 10 | City-wise Analysis | `src/city_analysis.py` | Completed | `5` PNGs, `8` reports (`604` pairs, `57` collisions), `4` tests passed |
| 11 | Business Insights & Recommendations | `src/business_insights.py` | Completed | `4` PNGs, `4` reports (`29` KPIs, `8` risks, `7` recs), `4` tests passed |
| 12 | Consolidated Dashboards & PNG Catalog | `src/visualization.py` | Completed | `4` dashboards, `35/35` PNGs Pillow-verified, catalog + summary, `2` tests passed |
| 13 | Chronological Sales Forecasting | `src/forecasting.py` | Completed | `1` PNG, `3` reports, strict `2015–2016` → `2017` split, `4` tests passed |
| 14 | Testing & Validation | `tests/` (13 suites, `86` tests), `outputs/reports/FINAL_TEST_REPORT.md` | Completed | `86 passed, 0 failed, 2 upstream warnings` |
| 15 | Final Technical & Project Docs | `PROJECT_FINAL_REPORT.md` + 6 guides/reports + `FINAL_RISK_REGISTER.md` | Completed | Verified figures & `0` broken MD links |
| 16 | Portfolio Preparation | `PORTFOLIO_SUMMARY.md`, resume, 10 slides, 5-min demo, screenshots, 20 viva Q&As | Completed | All factual, linked to genuine PNGs |
| 17 | GitHub Release Preparation | Local `.git`, `.gitignore`, `GITHUB_RELEASE_CHECKLIST.md` | Ready (Not Published) | No remote / commit / push (awaiting approval) |
| 18 | Final Submission Package | `SUBMISSION_PACKAGE/` (16 docs incl. `.docx`, `6` PNGs, `6` summary reports) | Completed | `0` restricted CSVs copied |

---

## Verified Final Metrics

### Core Business KPIs (`data/processed/superstore_cleaned.csv`, `9,993 × 21`)
- Total Sales: `$2,296,919.49` | Total Profit: `$286,409.08` | Overall Margin: `12.47%`
- Unique Orders: `5,009` | AOV: `$458.56` | Units Sold: `37,871` | Avg Discount: `15.62%`
- Loss-Making Line Items: `1,870` (`18.71%`, total loss `-$156,119.23`)
- Discount Cliff: `0%` → `29.51%` margin (`0.00%` loss rate) vs `>=30%` → `96.77%` loss rate (`-$135,364.00` net profit)
- Categories: Technology (`17.40%`, `404` IDs / `413` pairs), Office Supplies (`17.04%`, `1,083` IDs / `1,098` pairs), Furniture (`2.49%`, `375` IDs / `383` pairs)
- Cities: `604` `(City, State)` pairs (`57` shared city names); `138` loss-making cities (`-$104,900.34`)
- Customers: `793` unique, `781` repeat (`98.49%`); `126` At Risk RFM customers (`$556,527.14` historical sales)

### Chronological Forecasting (2017 Holdout, `12` months; Train `2015-01`..`2016-12`)
| Model | MAE (USD) | RMSE (USD) | MAE % of Mean |
| :--- | ---: | ---: | ---: |
| Random Forest (Lag + Calendar) | `$11,990.81` | `$14,994.15` | `19.62%` |
| Seasonal Naive (Lag 12) | `$15,467.89` | `$18,985.70` | `25.32%` |
| Ridge Regression (Lag + Calendar) | `$16,516.78` | `$19,588.04` | `27.03%` |
| 3-Month Moving Average | `$18,787.40` | `$25,181.42` | `30.75%` |
| Naive (Last Month) | `$24,148.23` | `$28,048.46` | `39.52%` |

### Quality & Integrity Verification
- `python main.py`: **Exit code `0` in `14.41s`** (`35/35` PNGs Pillow-verified, `3.20 MiB`)
- `python -m compileall main.py src tests`: **Exit code `0`**
- `python -m pytest -v`: **`86 passed, 0 failed, 2 warnings in 34.70s`** (upstream `seaborn/matrix.py` `PendingDeprecationWarning` only)
- Raw dataset integrity: `SHA-256: 58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97` (unchanged)
- Privacy & secrets scan: `0` personal path leaks, `0` secrets, restricted dataset CSVs excluded in `.gitignore`
