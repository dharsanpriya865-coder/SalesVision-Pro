# SalesVision Pro – Comprehensive Final Risk Assessment

**Assessment Date:** 2026-12-22  
**Project Path:** `./SalesVision_Pro`  
**Raw Dataset SHA-256:** `58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97` (verified unchanged)  
**Scope Note:** All 12 requested risk categories were empirically audited against source files, datasets, `47` CSV reports, `30` PNG charts, tests, and environment dependencies. Note that **Phase 11 (`src/business_insights.py`) was already implemented in the preceding turn** and is preserved intact; `src/visualization.py` and `notebooks/SalesVision_Analysis.ipynb` remain pending/placeholder.

---

## Executive Summary

| Severity | Count | Resolved / Mitigated | Open (Tracked) |
| :--- | :---: | :---: | :---: |
| **Critical** | 1 | 1 (`RA-08a`: missing plotting libraries) | 0 |
| **High** | 4 | 3 (`RA-02`, `RA-03`, `RA-06` partially mitigated) | 1 (`RA-10a` licensing caveat — inherent) |
| **Medium** | 10 | 3 | 7 |
| **Low** | 6 | 1 | 5 |

- **CSVs audited:** `47` files | **Infinite values:** `0` | **Unexpected numeric NaNs:** `0`
- **Security scan:** `0` secrets/API keys, `0` unsafe `eval`/`exec`/`pickle.load`/`shell=True` calls
- **Disk footprint:** `data/` `6.90 MiB` (max `2.50 MiB`), `outputs/charts/` `2.34 MiB`, `outputs/reports/` `0.76 MiB`
- **Clean load speed:** `48.27 ms` (`superstore_cleaned.csv`, `9,993 × 21`)

---

## Detailed Risk Register (12 Categories)

### 1. Data Integrity and Financial Calculation Risks

#### `RA-01a` – Source Rounding Accumulation in Aggregated CSVs
- **Description:** Rounding per-group sums to 2 decimal places causes minor drift when summing back to dataset totals (`customer_metrics_full.csv` / `rfm_segment_summary.csv`: `dProfit = $0.1195`; `city_performance_full.csv`: `dProfit = $0.0605`; `yearly_sales.csv`: `dSales = $0.0117`). By contrast, `product_performance_full.csv` (4 decimals) has exact `$0.0000` drift.
- **Severity:** **Low**
- **Probability:** High (occurs whenever rounded display values are re-summed)
- **Impact:** Minor (`<= 0.00004%` on total profit) — could trigger strict equality assertions if downstream code sums rounded CSVs instead of `superstore_cleaned.csv`.
- **Affected Files:** `src/customer_analysis.py`, `src/city_analysis.py`, `src/sales_analysis.py`
- **Recommended Solution:** Keep downstream calculations sourced from unrounded `superstore_cleaned.csv`, and consider 4-decimal precision for exported financial CSVs where exact audit reconciliation is required.
- **Verification Method:** Compare column sums of all 15 aggregate CSVs against `superstore_cleaned.csv` (`Sales = $2,296,919.4883`, `Profit = $286,409.0805`).
- **Current Status:** **Open (Accepted / Documented)**

#### `RA-01b` – Exact Duplicate Removal & Negative Profit Preservation
- **Description:** Raw dataset (`9,994` rows) contains `1` exact duplicate excluding `Row ID` (`Row ID 3407`) and `1,871` negative-profit rows (`1,870` retained after removing `3407`). Reconciled diff: `Sales -$281.3720`, `Profit +$12.0588`.
- **Severity:** **Low**
- **Probability:** Low (enforced by tests)
- **Impact:** High if regressed (would distort totals or hide losses).
- **Affected Files:** `src/data_cleaning.py`, `tests/test_data_cleaning.py`
- **Recommended Solution:** Maintain existing automated regression tests checking raw-vs-cleaned reconciliation.
- **Verification Method:** `tests/test_data_cleaning.py::TestCleanSalesDataReal::test_real_dataset_cleaning_integrity` + raw SHA-256 check.
- **Current Status:** **Resolved / Mitigated (Verified)**

#### `RA-01c` – AOV & Profit Margin Grain Mismatch
- **Description:** Line-item mean sales (`$229.86`) differs from order-level AOV (`$458.56` across `5,009` unique orders). Simple average of row margins distorts revenue-weighted margin (`12.4693%`).
- **Severity:** **Medium**
- **Probability:** Medium (common analytics mistake)
- **Impact:** High if miscomputed (50% AOV error).
- **Affected Files:** `src/sales_analysis.py`, `src/analysis_utils.py`, `src/business_insights.py`
- **Recommended Solution:** Continue using `safe_profit_margin(sum(Profit), sum(Sales))` and distinct `Order ID` denominators.
- **Verification Method:** `tests/test_sales_analysis.py::test_sales_kpis_order_level_aov` and `test_safe_profit_margin_handles_zero_sales`.
- **Current Status:** **Resolved / Mitigated (Verified)**

---

### 2. Product ID and Product Name Mapping Risks

#### `RA-02a` – Mislabeled `unique_product_pairs` Column in `category_performance.csv`
- **Description:** `category_performance.csv` named a column `unique_product_pairs` but aggregated `Product ID.nunique()` (`404 + 375 + 1,083 = 1,862`), undercounting actual unique `(Product ID, Product Name)` pairs (`413 + 383 + 1,098 = 1,894`).
- **Severity:** **High**
- **Probability:** Certain (reproduced on current output)
- **Impact:** Medium–High (misleading SKU diversity metric in category reporting).
- **Affected Files:** `src/product_analysis.py`, `outputs/reports/products/category_performance.csv`, `tests/test_product_analysis.py`
- **Recommended Solution:** Export both `unique_product_ids` (`1,862` total) and true `unique_product_pairs` (`1,894` total), and assert both sums in pytest.
- **Verification Method:** Regenerate Phase 8 outputs and confirm `cat_df["unique_product_ids"].sum() == 1862` and `cat_df["unique_product_pairs"].sum() == 1894` via `tests/test_product_analysis.py`.
- **Current Status:** **Fixed & Re-verified** *(see verification section below)*

#### `RA-02b` – Source Data Colliding SKUs (`32` IDs → >1 Name; `16` Names → >1 ID)
- **Description:** Original Sample Superstore reuses `32` `Product ID`s across distinct product names and assigns `16` names to multiple IDs.
- **Severity:** **High**
- **Probability:** Certain (inherent in source CSV)
- **Impact:** Medium (merging on either column alone conflates distinct products).
- **Affected Files:** `src/product_analysis.py`, `data/raw/Sample_Superstore.csv`
- **Recommended Solution:** Group strictly on `(Product ID, Product Name, Category, Sub-Category)` and maintain `product_id_name_ambiguities.csv`. Do not invent SKU mappings without an authoritative ERP catalog.
- **Verification Method:** `tests/test_product_analysis.py::test_preserves_product_id_name_ambiguities` (`len(prod_df) == 1894`, `32` / `16` counts verified).
- **Current Status:** **Mitigated (Source limitation documented)**

---

### 3. City and State Grouping Risks

#### `RA-03` – Homonymous City Names Across Multiple States (`57` Collisions)
- **Description:** `57` city names appear in multiple states (`Springfield`: 4, `Columbia`: 4, `Columbus`: 3, `Jackson`: 3, etc.). `531` unique city names vs. `604` unique `(City, State)` pairs.
- **Severity:** **High**
- **Probability:** Certain if grouped by `City` alone
- **Impact:** High (distorts top-city sales/profit and hides loss-making cities).
- **Affected Files:** `src/city_analysis.py`, `tests/test_city_analysis.py`
- **Recommended Solution:** Group strictly by `(City, State, Region)` and document collisions in `homonymous_city_collisions.csv`.
- **Verification Method:** `tests/test_city_analysis.py::test_city_keyed_by_city_state_prevents_collisions` (`len == 604`, `city_state` unique, `57` collisions).
- **Current Status:** **Mitigated (Verified)**

---

### 4. Customer RFM Calculation Risks

#### `RA-04` – Arbitrary Tie-Breaking at Discrete `Frequency` Boundaries
- **Description:** Using `rank(method="first")` for `pd.qcut(q=5)` yields exact overlap across adjacent `f_score` quintiles: `f_score 1/2` overlap at `frequency = 4`, `2/3` at `frequency = 5`, and `3/4` at `frequency = 7`. Customers with identical order counts receive different scores based on Customer ID alphabetical order.
- **Severity:** **Medium**
- **Probability:** Certain (present in current `rfm_segmentation.csv`)
- **Impact:** Medium (affects borderline segment assignments between adjacent cohorts, though macro value insights remain valid).
- **Affected Files:** `src/customer_analysis.py`, `outputs/reports/customers/rfm_segmentation.csv`
- **Recommended Solution:** Document the tie-breaking limitation explicitly (already noted in `customer_summary.txt`); for production CRM campaigns, replace quantile ranking on discrete counts with fixed business thresholds (e.g., `1–3`, `4–5`, `6–7`, `8–9`, `10+` orders).
- **Verification Method:** Inspect `rfm.groupby("f_score")["frequency"].agg(["count", "min", "max"])`.
- **Current Status:** **Open (Documented Limitation)**

---

### 5. Statistical Analysis and Misleading Interpretation Risks

#### `RA-05a` – Nonlinearity & Skewness Distortion (Pearson vs. Spearman)
- **Description:** `Sales` skewness is **`12.9721`** and `Profit` skewness is **`7.5610`**. For `Discount` vs `Profit`, Pearson `r = -0.2195` substantially understates the monotonic relationship compared to **Spearman `ρ = -0.5432`** (2.47× stronger). IQR fences also flag `11.68%` (`1,167` rows) of right-skewed `Sales` as statistical "outliers" even though they are valid large orders.
- **Severity:** **Medium**
- **Probability:** High (if readers interpret Pearson or IQR literally)
- **Impact:** Medium (underestimates discount-profit severity or tempts removing valid high-value sales).
- **Affected Files:** `src/exploratory_analysis.py`, `outputs/reports/eda_summary.txt`
- **Recommended Solution:** Pair Pearson with Spearman in `eda_summary.txt` (both are already exported in `correlation_analysis.csv`) and explicitly note that valid high-value orders should NOT be trimmed as errors.
- **Verification Method:** Verify `correlation_analysis.csv` contains both `pearson_r` and `spearman_rho` columns.
- **Current Status:** **Partially Mitigated (Open enhancement for text summary)**

#### `RA-05b` – Correlation vs. Causation & Missing COGS/Freight Breakdown
- **Description:** Heavy discounts coincide with negative profit (`96.77%` loss rate for `Discount >= 30%`), but the dataset lacks unit COGS, freight cost, and competitive pricing data. Treating observed historical losses as guaranteed recoverable savings would mislead executives.
- **Severity:** **Medium**
- **Probability:** Medium
- **Impact:** Medium–High (overstated ROI expectations)
- **Affected Files:** `outputs/reports/business_insights.txt`, `outputs/reports/business_recommendations.csv`
- **Recommended Solution:** Retain explicit caveats recommending controlled A/B pricing pilots (already implemented in `src/business_insights.py`).
- **Verification Method:** Review `caveat_or_assumption` column in `business_recommendations.csv`.
- **Current Status:** **Mitigated (Verified)**

---

### 6. Machine Learning Data Leakage and Model Evaluation Risks

#### `RA-06` – Random Train/Test Split & Post-Order Feature Risk for Forecasting
- **Description:** `src/data_preprocessing.py` correctly prevents classical leakage (`fit_transform` on train only, `remainder="drop"`, identifiers/target/post-shipment columns excluded). However, `prepare_ml_features` uses a **random 80/20 split** (`train_test_split`), which is appropriate for cross-sectional line-item regression experiments but would leak future temporal trends if used for **time-series forecasting**. Additionally, retrospective RFM scores must never be joined back into historical order-level training sets.
- **Severity:** **High** (if future ML forecasting reuses random split blindly)
- **Probability:** Medium (depends on future Phase ML modeling)
- **Impact:** High (overly optimistic validation metrics in production forecasting)
- **Affected Files:** `src/data_preprocessing.py`, `src/customer_analysis.py`
- **Recommended Solution:** When building predictive models in future work, enforce a **chronological train/validation/test split** (e.g., train 2014–2016, test 2017) for forecasting tasks, and compute rolling point-in-time RFM features strictly from orders prior to each target date.
- **Verification Method:** `tests/test_data_preprocessing.py::TestMlPreprocessingPipeline` verifies train-only fitting, ID/target exclusion, and zero NaNs.
- **Current Status:** **Resolved (Verified)** — Implemented `src/forecasting.py` with strict chronological split (`2015-01`..`2016-12` train → `2017-01`..`2017-12` holdout), strictly causal `shift(>=1)` lag/rolling features, MAE/RMSE model comparison (`Random Forest` RMSE `$14,994.15` vs `Seasonal Naive` `$18,985.70`), and `tests/test_forecasting.py` (`4 passed`).

---

### 7. Performance and Memory Risks

#### `RA-07` – Current Dataset Footprint & Scalability
- **Description:** `superstore_cleaned.csv` loads in `48.27 ms` (~`3.21 MiB` RAM), and `main.py` completes Phases 3–10 in `15.06s` (mostly Matplotlib PNG rendering). Memory and runtime are negligible at 10k rows; scaling to 1M+ rows would require switching away from row-wise `.iterrows()` in `src/data_cleaning.py` audit logging.
- **Severity:** **Low**
- **Probability:** Low (for current project scope)
- **Impact:** Low currently; Medium at 100× dataset scale.
- **Affected Files:** `src/data_cleaning.py`, `main.py`
- **Recommended Solution:** No optimization needed for 10k rows; vectorize audit construction only if targeting 1M+ row datasets.
- **Verification Method:** `python main.py` execution timing (`15.06s`).
- **Current Status:** **Open (Acceptable for current scale)**

---

### 8. Dependency and Compatibility Risks

#### `RA-08a` – Missing `matplotlib` & `seaborn` Packages (Previously Critical)
- **Description:** Listed in `requirements.txt` but absent in initial Python 3.12 environment.
- **Severity:** **Critical**
- **Probability:** Certain (previously blocked Phases 6–10)
- **Impact:** Critical (chart generation failed)
- **Affected Files:** Local Python environment, `requirements.txt`
- **Recommended Solution:** Install `matplotlib>=3.7.0` and `seaborn>=0.12.0`.
- **Verification Method:** Verified installed versions: `matplotlib 3.11.2`, `seaborn 0.13.2`; all `30` PNG charts generated and Pillow-verified.
- **Current Status:** **Resolved (Verified)**

#### `RA-08b` – Unpinned Upper Bounds & Upstream `seaborn/matrix.py` Warning
- **Description:** `requirements.txt` uses open-ended `>=` constraints. Local environment runs `pandas 3.0.6`, `numpy 2.5.3`, `matplotlib 3.11.2`, `seaborn 0.13.2`, while Google Colab typically ships older versions (`pandas 2.x`, `matplotlib 3.8–3.10`). Also, `seaborn 0.13.2` emits `1` `PendingDeprecationWarning` with `matplotlib 3.11.2` (`set_bad`).
- **Severity:** **Medium**
- **Probability:** Medium
- **Impact:** Low–Medium (possible minor API/warning differences between local and Colab)
- **Affected Files:** `requirements.txt`, `tests/test_exploratory_analysis.py`
- **Recommended Solution:** Keep pandas 2.x/3.x compatible code (already done — `0` warnings from project code) and test `SalesVision_Analysis.ipynb` inside Google Colab before final submission.
- **Verification Method:** Full test run in Colab runtime during notebook phase.
- **Current Status:** **Open (Low operational risk)**

---

### 9. File Paths, Permissions and Output-Generation Risks

#### `RA-09a` – Local Absolute User Path Embedded in `data_overview.txt`
- **Description:** `outputs/reports/data_overview.txt` previously printed the full local Windows path exposing the local username if committed publicly to GitHub.
- **Severity:** **Medium**
- **Probability:** Previously certain
- **Impact:** Low–Medium (privacy & reproducibility hygiene on public GitHub)
- **Affected Files:** `src/data_loader.py`, `outputs/reports/data_overview.txt`
- **Recommended Solution:** Format `source_path` relative to `PROJECT_ROOT` when generating `data_overview.txt` (or scrub absolute prefix before pushing to GitHub).
- **Verification Method:** Confirm no local user-directory path strings remain in any tracked file.
- **Current Status:** **Resolved (Verified)** — Added `_display_source_path()` in `src/data_loader.py`, regenerated `data_overview.txt` (`Source File : data/raw/Sample_Superstore.csv`), and scrubbed risk docs.

#### `RA-09b` – Sandbox `MPLCONFIGDIR` Permission Notice & Empty `outputs/cleaned_data/`
- **Description:** Matplotlib warns that `%LOCALAPPDATA%\matplotlib` is non-writable in the sandbox and falls back to a temp directory. Also, `outputs/cleaned_data/` contains `0` files because cleaned datasets are stored under `data/processed/`.
- **Severity:** **Low**
- **Probability:** Certain in sandboxed runs
- **Impact:** Low (cosmetic/organizational only; charts generate cleanly).
- **Affected Files:** `outputs/cleaned_data/`, `src/analysis_utils.py`
- **Recommended Solution:** Document canonical cleaned path (`data/processed/superstore_cleaned.csv`) or copy a final export into `outputs/cleaned_data/` during final packaging.
- **Verification Method:** Inspect `outputs/cleaned_data/` and `data/processed/`.
- **Current Status:** **Open (Minor housekeeping)**

---

### 10. Security, GitHub and Dataset Licensing Risks

#### `RA-10a` – Tableau Sample Superstore Licensing Restriction
- **Description:** `Sample_Superstore.csv` is Tableau Software proprietary sample benchmark data with **no formal open-source license** (MIT / Apache / CC BY). It is broadly accepted for educational and non-commercial portfolio projects, **not** commercial resale or standalone redistribution.
- **Severity:** **High** (for commercial/redistribution use; Low for internship/educational portfolio)
- **Probability:** Certain (inherent to dataset)
- **Impact:** Legal/compliance restriction if reused commercially.
- **Affected Files:** `data/raw/Sample_Superstore.csv`, `data/DATASET_INFO.md`, `README.md`
- **Recommended Solution:** Keep repository clearly labeled educational/non-commercial with proper Tableau attribution (already documented). If commercial deployment is ever needed, replace with a CC BY 4.0 / CC0 dataset.
- **Verification Method:** Check attribution notice in `data/DATASET_INFO.md` and `README.md`.
- **Current Status:** **Mitigated (Excluded from Git)** — Uncommented `data/raw/*.csv`, `data/processed/*.csv`, and `outputs/cleaned_data/*.csv` in `.gitignore` so restricted dataset CSVs are never staged or published; attribution and download instructions preserved in `data/DATASET_INFO.md` and `README.md`.

#### `RA-10b` – Git Repository Not Initialized / No Secrets Found
- **Description:** Automated regex scan found **zero** API keys, tokens, passwords, or unsafe code (`eval`, `exec`, `pickle.load`, `shell=True`). However, `.git/` does not exist yet, and `.gitignore` should be reviewed before committing (raw/processed CSVs are small: `6.90 MiB` total, well below GitHub's `100 MiB` file limit).
- **Severity:** **Low**
- **Probability:** Low
- **Impact:** Low (deployment step pending).
- **Affected Files:** `.gitignore`, repository root
- **Recommended Solution:** Initialize Git repository during GitHub deployment phase and double-check `git status` before pushing.
- **Verification Method:** Confirm no `.env` or secret files exist; run regex scan (0 hits).
- **Current Status:** **Resolved (Local Git initialized, NOT published)** — Initialized local `.git` repository, verified `.gitignore` excludes restricted CSVs/caches/secrets, and reviewed staged files without committing or pushing remotely.

---

### 11. Missing Implementations and Placeholder Modules

#### `RA-11a` – Unimplemented `src/visualization.py` and Skeleton Notebook
- **Description:** `src/visualization.py` is `0` bytes, and `notebooks/SalesVision_Analysis.ipynb` (`4,007` bytes) contains empty placeholder code cells rather than runnable analysis code.
- **Severity:** **Medium**
- **Probability:** Certain
- **Impact:** Medium (Codomax submission requires a runnable Google Colab notebook).
- **Affected Files:** `src/visualization.py`, `notebooks/SalesVision_Analysis.ipynb`
- **Recommended Solution:** Implement consolidated dashboard/visualization helper (if desired) and populate/execute `SalesVision_Analysis.ipynb` end-to-end in Google Colab before submission.
- **Verification Method:** Run all notebook cells top-to-bottom in Colab without errors.
- **Current Status:** **Resolved (Verified)** — Fully implemented `src/visualization.py` (`4` consolidated dashboards, `35/35` Pillow-verified PNGs, `visualization_catalog.csv`, `visualization_summary.txt`) and completed `notebooks/SalesVision_Analysis.ipynb` (`25` cells, `12` code cells executed sequentially in Python 3.12 with `0` errors; ready for Google Colab).

#### `RA-11b` – `main.py` Runs Phases 3–10 Only (Excludes Phase 11)
- **Description:** `main.py` currently invokes Phases 3–10 and does not yet call `src.business_insights.run_business_insights_pipeline`.
- **Severity:** **Low**
- **Probability:** Certain
- **Impact:** Low (`python -m src.business_insights` runs standalone).
- **Affected Files:** `main.py`
- **Recommended Solution:** Wire Phase 11 into `main.py` once approved so one command reproduces the full project.
- **Verification Method:** Run `python main.py` and confirm Phase 11 logs & outputs refresh.
- **Current Status:** **Resolved (Verified)** — Updated `main.py` to run Phases 3–10, Phase 11 (`business_insights`), Phase 13 (`forecasting`), and Phase 12 (`visualization`) in order (`14.41s`), verified by `tests/test_pipeline.py`.

---

### 12. Documentation and Phase Tracking Inconsistencies

#### `RA-12` – Phase Numbering Drift Across Plans & Docs
- **Description:** Three different phase maps appear across project history: (a) initial 18-phase table (`Phase 11 = Data Visualization`, `Phase 12 = Business Insights`), (b) reference to a "16-phase plan", and (c) current `PHASE_PROGRESS.md` (`Phase 11 = Business Insights`, `src/visualization.py` still pending). Additionally, `data/DATASET_INFO.md` retains its original Phase 2 status framing.
- **Severity:** **Medium**
- **Probability:** Certain
- **Impact:** Low–Medium (potential confusion for reviewers / internship graders).
- **Affected Files:** `PHASE_PROGRESS.md`, `README.md`, `data/DATASET_INFO.md`
- **Recommended Solution:** Standardize one authoritative phase table in `PHASE_PROGRESS.md` and `README.md` mapping Phase numbers cleanly to completed modules and remaining deliverables (Notebook, GitHub, LinkedIn, Codomax submission).
- **Verification Method:** Manual consistency check across `README.md`, `PHASE_PROGRESS.md`, and module docstrings.
- **Current Status:** **Resolved (Verified)** — Consolidated one authoritative Phase 1–18 table across `README.md` and `PHASE_PROGRESS.md`.

---

## Remediation Pass Verification (Final)

- **`python main.py`:** Exit code `0` in `14.41s` (Phases 3–12 + Forecasting; `35/35` Pillow-verified PNGs).
- **`python -m compileall main.py src tests`:** Exit code `0`.
- **`python -m pytest -v`:** **`82 passed, 0 failed, 2 warnings in 34.41s`** (only upstream `seaborn/matrix.py` `PendingDeprecationWarning`).
- **`notebooks/SalesVision_Analysis.ipynb`:** Valid `nbformat 4.5`, `25` cells, `12/12` code cells executed sequentially with zero errors; cell 12 output refreshed to show `35/35` Pillow-verified PNGs.
- **Raw CSV integrity:** SHA-256 `58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97` (unchanged).
- **Still intentionally open (non-blocking):** `RA-01a` (2-decimal rounding drift `<= $0.12`), `RA-02b` (source colliding SKUs, documented), `RA-04` (RFM `f_score` tie-breaks documented), `RA-05a` (skewness note), `RA-07` (scale note), `RA-08b` (upstream seaborn warning / unpinned upper bounds), `RA-09b` (sandbox `MPLCONFIGDIR` notice / empty `outputs/cleaned_data/`).
