# SalesVision Pro – Genuine Project Screenshots & Visual Index

All visuals below are **genuine generated PNG charts** produced directly from `data/processed/superstore_cleaned.csv` and validated with Pillow (`35 / 35` valid, cataloged in `outputs/reports/visualization_catalog.csv`).

## Consolidated Executive Dashboards (`outputs/charts/dashboards/`)
1. **Executive Sales Overview Dashboard** — [dashboard_executive_overview.png](outputs/charts/dashboards/dashboard_executive_overview.png)  
   *Yearly sales/profit, monthly revenue trend, category margins, regional sales & profit.*
2. **Product & Profitability Dashboard** — [dashboard_product_profitability.png](outputs/charts/dashboards/dashboard_product_profitability.png)  
   *Top 10 products by sales, sub-category profit, discount vs. margin, high-sales/low-profit SKU portfolio.*
3. **Customer & RFM Dashboard** — [dashboard_customer_rfm.png](outputs/charts/dashboards/dashboard_customer_rfm.png)  
   *Order frequency distribution, RFM segment revenue share, R×F monetary heatmap, Pareto concentration curve.*
4. **Geographic Performance Dashboard** — [dashboard_geographic_performance.png](outputs/charts/dashboards/dashboard_geographic_performance.png)  
   *Top 10 cities by sales, bottom 10 cities by profit, top 10 states, regional margins.*

## Key Analytical Highlights
- **Discount Cliff:** [discount_cliff_profit_impact.png](outputs/charts/business_insights/discount_cliff_profit_impact.png)
- **Top Loss Drivers:** [top_loss_drivers_subcat_cities.png](outputs/charts/business_insights/top_loss_drivers_subcat_cities.png)
- **RFM Opportunity:** [customer_rfm_value_opportunity.png](outputs/charts/business_insights/customer_rfm_value_opportunity.png)
- **Monthly Sales & MoM Growth:** [monthly_sales_growth_trend.png](outputs/charts/sales/monthly_sales_growth_trend.png)
- **Correlation Heatmap (EDA):** [correlation_heatmap.png](outputs/charts/eda/correlation_heatmap.png)
- **Chronological Sales Forecast (2017 Holdout):** [monthly_sales_forecast_comparison.png](outputs/charts/forecasting/monthly_sales_forecast_comparison.png)

## Folder Totals (`35` PNGs)
| Folder | Count | Purpose |
| :--- | :---: | :--- |
| `outputs/charts/eda/` | 6 | Distributions, scatter, category/segment/region, trends, heatmap |
| `outputs/charts/sales/` | 5 | Yearly/quarterly/monthly growth, states, discount & quantity impact |
| `outputs/charts/products/` | 5 | Margins, top/bottom products, high-sales/low-profit, discount vs margin |
| `outputs/charts/customers/` | 5 | Top customers, order frequency, RFM segments/heatmap, Pareto curve |
| `outputs/charts/cities/` | 5 | Top/bottom cities, sales vs margin, worst 15 loss cities, states/regions |
| `outputs/charts/business_insights/` | 4 | Executive margin, discount cliff, loss drivers, RFM share |
| `outputs/charts/forecasting/` | 1 | Actual vs holdout forecast + MAE/RMSE comparison |
| `outputs/charts/dashboards/` | 4 | Consolidated 2×2 executive dashboards |
