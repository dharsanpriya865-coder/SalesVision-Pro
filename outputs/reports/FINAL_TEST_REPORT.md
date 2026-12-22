# SalesVision Pro – Final Test & Validation Report

**Date:** 2026-12-22  
**Python Environment:** Python `3.12.10`, `pytest 9.1.1`, `pandas 3.0.6`, `numpy 2.5.3`, `scikit-learn 1.9.1`, `matplotlib 3.11.2`, `seaborn 0.13.2`, `Pillow 13.0.0`

---

## 1. Summary Execution Results

| Check | Command | Result | Duration / Notes |
| :--- | :--- | :---: | :--- |
| Syntax / Bytecode Compilation | `python -m compileall main.py src tests` | **PASS (exit `0`)** | All `12` src + `13` test files + `main.py` |
| Full Automated Test Suite | `python -m pytest -v` | **PASS (`86 passed, 0 failed`)** | `34.70s`; `2` upstream warnings only |
| End-to-End Pipeline | `python main.py` | **PASS (exit `0`)** | Verified directly & via `test_pipeline.py` |
| Raw CSV Integrity | SHA-256 checksum | **PASS (unchanged)** | `58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97` |

---

## 2. Test Breakdown by File (`86` Total Tests)

| Test Suite | Tests | Coverage |
| :--- | :---: | :--- |
| `tests/test_data_loader.py` | `18` | `cp1252` loading, missing/empty/header-only/directory errors, encoding/type checks, inspection diagnostics, report creation |
| `tests/test_data_cleaning.py` | `15` | 5-digit ZIP formatting, exact duplicate removal vs split line-item retention, NBSP/whitespace normalization, invalid dates/numerics, negative profit preservation, non-mutation, real dataset reconciliation |
| `tests/test_data_preprocessing.py` | `9` | Calendar features, validation checks, target-leakage guard, identifier exclusion, train-only scaling/encoding, reproducibility |
| `tests/test_exploratory_analysis.py` | `8` | Summary stats, Pearson/Spearman bounds, IQR/Z-score outliers, category/segment/region totals, monthly chronology, loss overview, error guards, chart/report outputs |
| `tests/test_sales_analysis.py` | `6` | Safe margin zero-division, order-level AOV, YoY/QoQ/MoM reconciliation, discount/quantity impact, best/worst periods, outputs & errors |
| `tests/test_product_analysis.py` | `5` | `32`/`16` ID/name ambiguities, `unique_product_ids` (`1,862`) vs `unique_product_pairs` (`1,894`), rankings, loss-makers, discount/qty analysis, outputs |
| `tests/test_customer_analysis.py` | `6` | RFM tie handling & tiny inputs, customer reconciliation, snapshot `2017-12-31`, recency direction, loss summary, outputs |
| `tests/test_city_analysis.py` | `4` | `(City, State)` `604` pairs & `57` collisions, state/region totals, invalid inputs, no fabricated coordinates, outputs |
| `tests/test_business_insights.py` | `4` | Discount-band reconciliation, full real outputs/charts/risk-link integrity, invalid inputs, non-mutation |
| `tests/test_forecasting.py` | `4` | Strict chronological separation, perturbation leakage test, MAE/RMSE comparison, pipeline outputs & insufficient-period error |
| `tests/test_visualization.py` | `2` | 4 dashboards + Pillow metadata catalog, corrupt PNG detection |
| `tests/test_pipeline.py` | `1` | Full `main.py` end-to-end execution, raw SHA-256 check, `35+` valid PNGs, no local path in `data_overview.txt` |
| `tests/test_qa_deliverables.py` | `4` | Notebook schema/zero-placeholder/executed-outputs check, global CSV `inf`/NaN check, `.gitignore` restricted CSV check, privacy/secrets scan |

---

## 3. Warnings vs. Failures

- **Failures:** **`0`**
- **Errors:** **`0`**
- **Warnings (`2`, upstream non-blocking):** Both warnings originate inside `seaborn/matrix.py:243` (`PendingDeprecationWarning: The set_bad function will be deprecated in a future version...`) when running `sns.heatmap` under `matplotlib 3.11.2`. Zero warnings originate from SalesVision Pro project code.
