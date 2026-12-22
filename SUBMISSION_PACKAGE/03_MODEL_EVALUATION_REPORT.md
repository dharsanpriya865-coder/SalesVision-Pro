# SalesVision Pro – Forecasting Model Evaluation Report

**Module:** `src/forecasting.py`  
**Generated Chart:** `outputs/charts/forecasting/monthly_sales_forecast_comparison.png`  
**Generated Data:** `outputs/reports/forecasting/forecast_model_comparison.csv`, `forecast_predictions.csv`

---

## 1. Validation Design (Leak-Free)

- **Target Series:** Complete monthly total `Sales` (`48` periods: `2014-01` to `2017-12`).
- **History Initialization:** First `12` months (`2014-01`..`2014-12`) initialize `lag_12`.
- **Training Window:** `2015-01` to `2016-12` (`24` observations).
- **Chronological Holdout (Test) Window:** `2017-01` to `2017-12` (`12` observations; mean actual sales `$61,101.27`).
- **Leakage Safeguards:**
  - Strict chronological separation (`train_end < test_start`; no random shuffling).
  - Strictly causal features using `shift(>=1)`: `lag_1`, `lag_2`, `lag_3`, `lag_12`, `rolling_mean_3` (`shift(1).rolling(3).mean()`), `month_sin`, `month_cos`, `time_idx`.
  - `StandardScaler` inside `Ridge` pipeline fit strictly on training rows.
  - Perturbation unit test verifies modifying future sales cannot alter earlier lag features.

---

## 2. Holdout Performance Comparison (2017)

| Rank | Model | MAE (USD) | RMSE (USD) | MAE % of Mean |
| :---: | :--- | ---: | ---: | ---: |
| 1 | **Random Forest (Lag + Calendar)** | `$11,990.81` | `$14,994.15` | `19.62%` |
| 2 | Seasonal Naive (Lag 12) | `$15,467.89` | `$18,985.70` | `25.32%` |
| 3 | Ridge Regression (Lag + Calendar) | `$16,516.78` | `$19,588.04` | `27.03%` |
| 4 | 3-Month Moving Average | `$18,787.40` | `$25,181.42` | `30.75%` |
| 5 | Naive (Last Month) | `$24,148.23` | `$28,048.46` | `39.52%` |

---

## 3. Interpretation & Limitations

- `Random Forest (Lag + Calendar)` outperformed all baselines on both MAE (`22.5%` lower than Seasonal Naive) and RMSE (`21.0%` lower than Seasonal Naive).
- Because only **`24` training months** exist after initializing `lag_12`, holdout variance is naturally high (`~19.6%` MAE relative to mean monthly sales). Results should be interpreted as an honest proof-of-concept benchmark, **not** production-grade multi-year demand forecasting.
- One-step-ahead holdout assumes prior month actuals are observed at forecast time; multi-step recursive forecasting would compound errors further.
- For future production improvement: collect `>=5` years of daily/weekly sales, add promotional/holiday regressors, and apply expanding-window rolling cross-validation.
