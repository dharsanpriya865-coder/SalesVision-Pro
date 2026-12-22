# SalesVision Pro – Streamlit Community Cloud Deployment Guide

This guide covers deploying `app.py` to **Streamlit Community Cloud** cleanly, securely, and **without redistributing the restricted Sample Superstore CSV**.

---

## 1. Files Required on GitHub for Cloud Deployment

| File / Folder | Purpose |
| :--- | :--- |
| `app.py` | Main Streamlit entry point (`7` interactive Plotly pages) |
| `src/__init__.py` | Python package initializer |
| `src/app_helpers.py` | CSV upload validation, filtering, KPI bridge, and **synthetic demo-data fallback** |
| `src/ui_components.py` | Reusable BI design system, CSS, SVG icons, KPI/insight cards, Plotly theme & YoY trend deltas |
| `src/analysis_utils.py` | Shared validation, safe margin/growth helpers, Matplotlib setup |
| `src/data_loader.py` | Required schema constants & validation |
| `src/data_cleaning.py` | Data cleaning & audit engine (reused for uploaded CSVs) |
| `src/data_preprocessing.py` | Date/ML preprocessing helpers |
| `src/sales_analysis.py` | KPIs, time trends, discount & quantity impact |
| `src/product_analysis.py` | Category/sub-category/SKU performance & ambiguity check |
| `src/customer_analysis.py` | Customer LTV, frequency, and descriptive RFM |
| `src/city_analysis.py` | `(City, State, Region)` analysis & collision check |
| `src/business_insights.py` | Executive risks, recommendations, discount bands & report builder |
| `src/forecasting.py` | Chronological monthly sales forecasting (MAE / RMSE) |
| `requirements.txt` | Python package dependencies (incl. `Pillow`, `plotly`, `streamlit`) |
| `.streamlit/config.toml` | Theme, headless server, XSRF protection, usage stats off |
| `.gitignore` | Excludes `data/raw/*.csv`, `data/processed/*.csv`, `outputs/cleaned_data/*.csv`, `.env`, `.streamlit/secrets.toml` |

> **Restricted datasets are NOT uploaded.** When `app.py` runs on Streamlit Community Cloud where no local CSV exists, it automatically activates **Demo Mode** with deterministic synthetic retail data (`2021–2024`) and displays a clear banner so every page—including Sales Forecasting, RFM, and Downloads—works immediately. Users can upload their own Superstore-schema CSV in the sidebar.

---

## 2. Step-by-Step Deployment (After You Approve Publishing)

1. **Commit and push the approved repository to GitHub** (ensure `data/raw/*.csv` and `data/processed/*.csv` remain ignored by `.gitignore`).
2. Visit [share.streamlit.io](https://share.streamlit.io/) and sign in with GitHub.
3. Click **New app** / **Create app**.
4. Configure deployment settings:
   - **Repository:** `dharsanpriya865-coder/SalesVision-Pro` (`https://github.com/dharsanpriya865-coder/SalesVision-Pro`)
   - **Branch:** `main`
   - **Main file path:** `app.py`
   - **Advanced settings → Python version:** `3.12` (compatible with `3.10–3.12`)
5. Leave **Secrets** empty (this app requires **no** API keys, passwords, or secrets).
6. Click **Deploy!** and wait for dependency installation (`requirements.txt`).
7. **Post-deployment verification checklist:**
   - Confirm the **Demo Mode Active** banner appears.
   - Click through all `7` pages (`Executive Overview`, `Sales & Trends`, `Product Performance`, `Customer & RFM`, `City & Regional`, `Sales Forecasting`, `Insights & Reports`).
   - Test uploading a valid Superstore-schema CSV via the sidebar uploader.
   - Test downloading reports from **Insights & Reports**.

---

## 3. Troubleshooting

- **`ModuleNotFoundError` on startup:** Confirm `requirements.txt` is at the repository root and matches the deployed branch.
- **CSV upload fails:** Verify the uploaded CSV contains the 21 expected Superstore columns (`Row ID` through `Profit`) encoded as UTF-8, `cp1252`, or `latin1`.
- **Forecasting shows warning banner:** Narrow filters may leave fewer than `21` monthly periods; widen the date range to enable chronological `lag_12` forecasting.
- **Theme / telemetry:** Managed automatically by `.streamlit/config.toml` (`gatherUsageStats = false`).

---

## 4. Local Regression Safety

Deploying `app.py` does **not** alter the local CLI pipeline. Locally, `python main.py` continues to process `data/raw/Sample_Superstore.csv`, and `streamlit run app.py` continues to prefer your local cleaned dataset over Demo Mode.
