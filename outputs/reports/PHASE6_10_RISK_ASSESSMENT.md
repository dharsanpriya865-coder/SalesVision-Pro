# SalesVision Pro – Phases 6–10 Problem & Risk Assessment

**Assessment Date:** 2026-12-22  
**Project Path:** `./SalesVision_Pro`  
**Baseline Test Result:** `42 passed in 7.10s` (0 failed, 0 warnings)  
**Raw Dataset SHA-256:** `58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97` (unchanged)  
**Performance Baseline:** Load `superstore_cleaned.csv` (`9,993 × 21`) in **`136.22 ms`**, deep memory **`3,370,051` bytes (`3.214 MiB`)**

---

## Risk Register

### R1 – Missing Visualization Dependencies (`matplotlib`, `seaborn`)
- **Severity:** **Critical**
- **Affected Files:** Python environment; `src/exploratory_analysis.py`, `src/sales_analysis.py`, `src/product_analysis.py`, `src/customer_analysis.py`, `src/city_analysis.py`
- **Problem Description:** `matplotlib` and `seaborn` are declared in `requirements.txt` but are **not installed** in the active Python 3.12.10 environment (`Pillow 13.0.0`, `pandas 3.0.6`, `numpy 2.5.3`, `scikit-learn 1.9.1`, `pytest 9.1.1` are installed).
- **Root Cause:** Local environment lacks the plotting packages required for Phases 6–10 chart generation.
- **Recommended Fix:** Install `matplotlib>=3.7.0` and `seaborn>=0.12.0` before executing Phase 6, and verify imports cleanly.

### R2 – City Name Collisions Across Multiple States (57 Homonymous Cities)
- **Severity:** **High**
- **Affected Files:** `src/city_analysis.py`, `tests/test_city_analysis.py`
- **Problem Description:** Grouping strictly by `City` merges **`57` distinct city names** that appear in multiple states (e.g., `Columbia`: 4 states, `Springfield`: 4 states, `Burlington`, `Franklin`, `Columbus`, `Jackson`, `Lancaster`, `Richmond`, `Fairfield`, `Florence`, `Concord`, `Lakewood`, `Roseville`, `Auburn`: 3 states each). Unique `City` names = `531`; unique `(City, State)` pairs = **`604`** (`0` pairs span multiple `Region`s).
- **Root Cause:** US cities commonly share names across state boundaries; city name alone is not a unique geographic key.
- **Recommended Fix:** Group all primary city-level metrics, rankings, margins, and charts by **`(City, State, Region)`** with a clear display label (`City, State`). Document collision counts transparently in the city report.

### R3 – Non-1:1 Relationship Between `Product ID` and `Product Name`
- **Severity:** **High**
- **Affected Files:** `src/product_analysis.py`, `src/exploratory_analysis.py`, `tests/test_product_analysis.py`
- **Problem Description:** **`32` `Product ID`s** map to multiple `Product Name`s (colliding/recycled SKUs), and **`16` `Product Name`s** map to multiple `Product ID`s. Unique `Product ID`s = `1,862`; unique `Product Name`s = `1,850`; unique `(Product ID, Product Name)` pairs = **`1,894`** (`0` IDs or names cross multiple Categories or Sub-Categories).
- **Root Cause:** Source dataset artifact inherited from the original Tableau Sample Superstore file.
- **Recommended Fix:** Do not fabricate SKU merges or overwrite product names. Group product-level tables by **`(Product ID, Product Name, Category, Sub-Category)`** and export an explicit ambiguity report (`product_id_name_ambiguities.csv`).

### R4 – RFM Scoring Quantile Ties & Retrospective Leakage Risk
- **Severity:** **Medium**
- **Affected Files:** `src/customer_analysis.py`, `tests/test_customer_analysis.py`
- **Problem Description:** Across `793` unique customers, `Frequency` (distinct orders) ranges from `1` to `17` with only `14` unique integer values (heavily clustered at 4–8 orders). Naive `pd.qcut(q=5)` can fail on duplicate bin edges or create skewed bins. Additionally, full-period RFM scores would cause temporal leakage if misused as order-time ML features.
- **Root Cause:** Discrete low-cardinality order counts create frequent quantile ties; RFM aggregates all historical orders up to the snapshot date.
- **Recommended Fix:** Use deterministic ranking (`rank(method="first")` for `qcut` with graceful fallback for tiny test DataFrames), fix snapshot date explicitly as `max(Order Date) + 1 day` (`2017-12-31`), document all scoring assumptions and tie-breaking, and mark RFM outputs strictly as descriptive (not order-time ML features).

### R5 – Incorrect AOV, Weighted Profit Margin, and Division-by-Zero Pitfalls
- **Severity:** **Medium**
- **Affected Files:** `src/sales_analysis.py`, `src/product_analysis.py`, `src/customer_analysis.py`, `src/city_analysis.py`, `src/exploratory_analysis.py`
- **Problem Description:** Computing Average Order Value as mean line-item `Sales` (`$229.86`) instead of `Total Sales / Unique Orders` (`$2,296,919.49 / 5,009 = $458.56`) understates AOV by ~50%. Averaging row-level profit margins distorts profitability relative to revenue-weighted margin (`sum(Profit) / sum(Sales) * 100 = 12.4693%`). Also, synthetic tests with zero sales could generate `inf` / `NaN`.
- **Root Cause:** Transaction-level grain (`Row ID`) differs from order-level grain (`Order ID`).
- **Recommended Fix:** Centralize a safe profit-margin helper (`np.where(sales != 0, profit / sales * 100, np.nan)`), compute AOV strictly on distinct `Order ID` counts, and handle MoM/YoY percentage growth division safely (first period `NaN`).

### R6 – Headless Matplotlib Backend & Memory Retention
- **Severity:** **Medium**
- **Affected Files:** All Phase 6–10 analysis modules
- **Problem Description:** Calling `matplotlib.pyplot` without a non-interactive backend on Windows automated runs can fail or hang; leaving figures open across 25+ charts wastes memory.
- **Root Cause:** Default interactive backends expect a GUI display server.
- **Recommended Fix:** Use `matplotlib.use("Agg")` before importing `pyplot`, and always close figures (`plt.close(fig)`) inside `try/finally` blocks.

### R7 – Missing Output Subdirectories & Pandas 3.0 Compatibility
- **Severity:** **Low**
- **Affected Files:** `outputs/charts/*`, `outputs/reports/*`, all new `src/*.py` modules
- **Problem Description:** Subdirectories `outputs/charts/{eda,sales,products,customers,cities}` and `outputs/reports/{sales,products,customers,cities}` do not exist yet. Also, pandas `3.0.6` deprecates `select_dtypes(include="object")` (emits `Pandas4Warning`).
- **Root Cause:** Phase 1 only created top-level `outputs/charts/` and `outputs/reports/`; environment runs pandas 3.0.6.
- **Recommended Fix:** Ensure every writer calls `mkdir(parents=True, exist_ok=True)`. Use `pd.api.types.is_string_dtype` / `include="number"` so code runs warning-free on both pandas 2.x and 3.x.

### R8 – Placeholder Source & Test Files (Expected)
- **Severity:** **Low**
- **Affected Files:** `src/exploratory_analysis.py`, `src/sales_analysis.py`, `src/product_analysis.py`, `src/customer_analysis.py`, `src/city_analysis.py`, `tests/test_sales_analysis.py`
- **Problem Description:** All six files exist as 0-byte placeholders from Phase 1.
- **Root Cause:** Phases 6–10 had not yet been implemented.
- **Recommended Fix:** Implement cleanly in sequential order (Phase 6 → 10), preserving Phases 1–5 untouched and reusing `src.data_preprocessing.load_cleaned_data` and `src.data_loader.validate_required_columns` to avoid duplicating loading/validation logic.

---

## Verification of Existing Baseline (Before Changes)

- `python -m pytest -v`: **42 passed in 7.10s**
- `Postal Code` check on `superstore_cleaned.csv` with `dtype={"Postal Code": str}`: **`9,993 / 9,993`** 5-digit strings
- Financial reconciliation baseline:
  - Total Sales: `$2,296,919.4883`
  - Total Profit: `$286,409.0805`
  - Revenue-weighted Profit Margin: `12.4693%`
  - Unique Orders: `5,009` | AOV: `$458.5585`
  - Negative-profit rows preserved: `1,870` (total loss: `-$156,119.2269`)
- **Discount values:** `[0.0, 0.1, 0.15, 0.2, 0.3, 0.32, 0.4, 0.45, 0.5, 0.6, 0.7, 0.8]`

---

## Resolution Status (Post-Phase 10 Verification)

| ID | Severity | Status | Action Taken |
| :---: | :---: | :---: | :--- |
| R1 | Critical | **Resolved** | Installed `matplotlib 3.11.2` and `seaborn 0.13.2`; verified all 26 PNG charts render cleanly. |
| R2 | High | **Mitigated** | `src/city_analysis.py` keys strictly on `(City, State, Region)` (`604` unique pairs) and exports `homonymous_city_collisions.csv` (`57` shared city names). |
| R3 | High | **Mitigated** | `src/product_analysis.py` keys strictly on `(Product ID, Product Name, Category, Sub-Category)` (`1,894` pairs) and exports `product_id_name_ambiguities.csv` (`32` colliding IDs, `16` shared names). |
| R4 | Medium | **Mitigated** | `src/customer_analysis.py` uses deterministic `rank(method="first")` RFM quintiles, snapshot `2017-12-31`, and documents retrospective leakage restrictions. |
| R5 | Medium | **Mitigated** | Centralized `safe_profit_margin` and `safe_pct_change` in `src/analysis_utils.py`; order-level AOV (`$458.56`); revenue-weighted margin (`12.47%`); IEEE-754 `-0.0` loss tolerance (`-1e-6`) reconciled `304` net-negative products across Phases 6 & 8. |
| R6 | Medium | **Mitigated** | Configured `matplotlib.use("Agg")` and guaranteed `plt.close(fig)` inside `save_figure`. |
| R7 | Low | **Mitigated** | All output writers call `mkdir(parents=True, exist_ok=True)`; pandas 3.0 compatible dtype checks (`0` project warnings). |
| R8 | Low | **Resolved** | Implemented Phases 6–10 modules and tests completely; `src/visualization.py` (Phase 11) and `src/business_insights.py` (Phase 12) remain untouched pending Phase 11+. |
