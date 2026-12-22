# SalesVision Pro – Technical Documentation

## 1. Architecture Overview

SalesVision Pro uses a modular, layered Python architecture designed for both local execution and Google Colab compatibility.

```text
data/raw/Sample_Superstore.csv  (read-only, cp1252, gitignored)
        │
        ▼
src/data_loader.py              (Phase 3: validation + inspection + relative-path reports)
        │
        ▼
src/data_cleaning.py            (Phase 4: normalization, dedup, audit -> data/processed/superstore_cleaned.csv)
        │
        ▼
src/data_preprocessing.py       (Phase 5: date features + leakage-free sklearn ColumnTransformer)
        │
        ├──► src/analysis_utils.py (shared safe KPIs, validation, headless Agg plotting)
        │
        ├──► src/exploratory_analysis.py  (Phase 6: EDA, correlations, outliers)
        ├──► src/sales_analysis.py        (Phase 7: KPIs, YoY/QoQ/MoM, discount/qty impact)
        ├──► src/product_analysis.py      (Phase 8: Category/SKU + ambiguity report)
        ├──► src/customer_analysis.py     (Phase 9: LTV, frequency, descriptive RFM)
        ├──► src/city_analysis.py         (Phase 10: (City, State) + collision report)
        ├──► src/business_insights.py     (Phase 11: KPI scorecard, risks, recommendations)
        ├──► src/forecasting.py           (Phase 13: chronological holdout forecasting)
        └──► src/visualization.py         (Phase 12: 4 dashboards + Pillow PNG catalog)
```

Orchestrated end-to-end by `main.py` (`python main.py`, ~`14.4s` total runtime).

---

## 2. Key Engineering Safeguards

- **Non-mutation:** Analytical functions copy validated DataFrames before transformation.
- **Encoding & Types:** `cp1252` raw loader; `UTF-8` cleaned/preprocessed exports; `Postal Code` always loaded with `dtype={"Postal Code": str}` and `.zfill(5)`.
- **Zero-division & IEEE-754 Safety:** `safe_profit_margin()` and `safe_pct_change()` prevent `inf`; `-1e-6` loss tolerance eliminates `-0.0` float noise.
- **Leakage Prevention:**
  - `data_preprocessing.py`: `remainder="drop"`, identifiers/target/constant/post-shipment columns excluded, `fit_transform` strictly on train split.
  - `forecasting.py`: chronological split (`train_end < test_start`), strictly causal `shift(>=1)` features, train-only scaling.
- **Pandas 2.x/3.x & Headless Plot Compatibility:** Avoids deprecated `select_dtypes(include="object")`; sets `matplotlib.use("Agg")` and closes every figure in `try/finally`.
- **Privacy & Licensing:** Relative source paths in reports; restricted dataset CSVs excluded in `.gitignore`.

---

## 3. Core Dependencies

| Package | Required | Verified Local Version |
| :--- | :--- | :--- |
| Python | 3.10+ | `3.12.10` |
| `pandas` | `>=2.0.0` | `3.0.6` |
| `numpy` | `>=1.24.0` | `2.5.3` |
| `scikit-learn` | `>=1.3.0` | `1.9.1` |
| `matplotlib` | `>=3.7.0` | `3.11.2` |
| `seaborn` | `>=0.12.0` | `0.13.2` |
| `Pillow` | transitive | `13.0.0` |
| `pytest` | `>=7.4.0` | `9.1.1` |
