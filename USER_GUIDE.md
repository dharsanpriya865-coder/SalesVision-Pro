# SalesVision Pro – User Guide

## Quick Start

Run the entire analytics, insights, forecasting, and dashboard pipeline with one command:

```bash
python main.py
```

Expected runtime: **~14–20 seconds** on the 9,994-row dataset.

---

## Running Individual Modules

| Task | Command | Primary Outputs |
| :--- | :--- | :--- |
| Data Loading & Overview | `python -m src.data_loader` | `outputs/reports/data_overview.txt`, 4 CSV summaries |
| Data Cleaning & Audit | `python -m src.data_cleaning` | `data/processed/superstore_cleaned.csv`, `data_cleaning_audit.csv` |
| Preprocessing & ML Pipeline | `python -m src.data_preprocessing` | `data/processed/superstore_preprocessed.csv`, `feature_summary.csv` |
| Exploratory Data Analysis | `python -m src.exploratory_analysis` | `outputs/charts/eda/` (6 PNGs), `eda_summary.txt`, 4 CSVs |
| Sales Analysis | `python -m src.sales_analysis` | `outputs/charts/sales/` (5 PNGs), `outputs/reports/sales/` (11 files) |
| Product Analysis | `python -m src.product_analysis` | `outputs/charts/products/` (5 PNGs), `outputs/reports/products/` (12 files) |
| Customer RFM Analysis | `python -m src.customer_analysis` | `outputs/charts/customers/` (5 PNGs), `outputs/reports/customers/` (7 files) |
| City-wise Analysis | `python -m src.city_analysis` | `outputs/charts/cities/` (5 PNGs), `outputs/reports/cities/` (8 files) |
| Business Insights | `python -m src.business_insights` | `business_insights.txt`, KPI/risk/rec CSVs, 4 PNGs |
| Chronological Forecasting | `python -m src.forecasting` | `outputs/reports/forecasting/` (3 files), 1 PNG |
| Dashboards & PNG Catalog | `python -m src.visualization` | `outputs/charts/dashboards/` (4 PNGs), `visualization_catalog.csv` |

---

## Running Automated Tests

```bash
python -m compileall main.py src tests
python -m pytest -v
```

---

## Key Outputs to Inspect First

1. **Executive Overview:** `outputs/charts/dashboards/dashboard_executive_overview.png`
2. **Business Narrative:** `outputs/reports/business_insights.txt`
3. **KPI Table:** `outputs/reports/kpi_summary.csv`
4. **Discount Impact:** `outputs/charts/business_insights/discount_cliff_profit_impact.png`
5. **Forecast Accuracy:** `outputs/reports/forecasting/forecasting_summary.txt`
6. **Chart Catalog:** `outputs/reports/visualization_catalog.csv`

---

## Important Usage Notes

- **Never overwrite `data/raw/Sample_Superstore.csv`.** All cleaned files are written to `data/processed/`.
- **Postal Codes:** Always load processed CSVs with `dtype={"Postal Code": str}` in Pandas so East Coast leading zeros are preserved.
- **RFM Scores:** Descriptive full-period customer segments only — do not feed into historical order-level ML predictions.
