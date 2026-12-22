"""SalesVision Pro complete pipeline entry point (Phases 3-12 + Forecasting).

Executes the verified end-to-end analytics pipeline sequentially without
modifying the original raw CSV dataset:
  - Phase 3:  Data loading & understanding
  - Phase 4:  Data cleaning & record-level audit
  - Phase 5:  Data preprocessing & leakage-free ML pipeline validation
  - Phase 6:  Exploratory Data Analysis (EDA)
  - Phase 7:  Sales performance analysis
  - Phase 8:  Product & category performance analysis
  - Phase 9:  Customer purchasing & descriptive RFM analysis
  - Phase 10: City-wise, state-wise & regional analysis
  - Phase 11: Executive business insights, risks & recommendations
  - Forecast: Chronological monthly sales forecasting (MAE / RMSE)
  - Phase 12: Consolidated dashboards & Pillow-verified visualization catalog
"""

from __future__ import annotations

import time
from typing import Any

from src.business_insights import run_business_insights_pipeline
from src.city_analysis import run_city_analysis_pipeline
from src.customer_analysis import run_customer_analysis_pipeline
from src.data_cleaning import run_cleaning_pipeline
from src.data_loader import run_data_loading_pipeline
from src.data_preprocessing import run_preprocessing_pipeline
from src.exploratory_analysis import run_eda_pipeline
from src.forecasting import run_forecasting_pipeline
from src.product_analysis import run_product_analysis_pipeline
from src.sales_analysis import run_sales_analysis_pipeline
from src.visualization import run_visualization_pipeline


def run_pipeline() -> dict[str, Any]:
    """Run the complete verified SalesVision Pro pipeline in order."""
    start = time.perf_counter()

    raw_df, p3_paths = run_data_loading_pipeline()
    print(f"[Phase 3] Loaded raw dataset: {raw_df.shape[0]:,} x {raw_df.shape[1]} | {len(p3_paths)} reports")

    cleaned_df, _, clean_metrics, p4_paths = run_cleaning_pipeline()
    print(
        f"[Phase 4] Cleaned dataset: {cleaned_df.shape[0]:,} x {cleaned_df.shape[1]} "
        f"(removed {clean_metrics['removed_row_count']}, "
        f"modified {clean_metrics['modified_unique_rows']}, "
        f"flagged {clean_metrics['flagged_unique_rows']}) | {len(p4_paths)} outputs"
    )

    prep_df, _, ml_info, p5_paths = run_preprocessing_pipeline()
    print(
        f"[Phase 5] Preprocessed dataset: {prep_df.shape[0]:,} x {prep_df.shape[1]} | "
        f"ML train={ml_info['train_shape']}, test={ml_info['test_shape']} | {len(p5_paths)} outputs"
    )

    p6 = run_eda_pipeline(df=cleaned_df)
    print(f"[Phase 6] EDA complete | {len(p6['report_paths'])} reports, {len(p6['chart_paths'])} charts")

    p7 = run_sales_analysis_pipeline(df=cleaned_df)
    print(f"[Phase 7] Sales analysis complete | {len(p7['report_paths'])} reports, {len(p7['chart_paths'])} charts")

    p8 = run_product_analysis_pipeline(df=cleaned_df)
    print(f"[Phase 8] Product analysis complete | {len(p8['report_paths'])} reports, {len(p8['chart_paths'])} charts")

    p9 = run_customer_analysis_pipeline(df=cleaned_df)
    print(f"[Phase 9] Customer RFM analysis complete | {len(p9['report_paths'])} reports, {len(p9['chart_paths'])} charts")

    p10 = run_city_analysis_pipeline(df=cleaned_df)
    print(f"[Phase 10] City-wise analysis complete | {len(p10['report_paths'])} reports, {len(p10['chart_paths'])} charts")

    p11 = run_business_insights_pipeline(df=cleaned_df)
    print(f"[Phase 11] Business insights complete | {len(p11['report_paths'])} reports, {len(p11['chart_paths'])} charts")

    fc = run_forecasting_pipeline(df=cleaned_df)
    print(
        f"[Forecast] Best model: {fc['metadata']['best_model_by_rmse']} "
        f"(RMSE=${fc['metadata']['best_rmse_usd']:,.2f}, MAE=${fc['metadata']['best_mae_usd']:,.2f}) | "
        f"{len(fc['report_paths'])} reports, {len(fc['chart_paths'])} chart"
    )

    p12 = run_visualization_pipeline(df=cleaned_df)
    print(
        f"[Phase 12] Visualization complete | {len(p12['dashboard_paths'])} dashboards, "
        f"{len(p12['catalog'])} total PNGs Pillow-verified"
    )

    elapsed = time.perf_counter() - start
    print(f"\nSalesVision Pro complete pipeline finished successfully in {elapsed:.2f}s.")
    return {
        "raw_shape": raw_df.shape,
        "cleaned_shape": cleaned_df.shape,
        "preprocessed_shape": prep_df.shape,
        "phase_11": p11,
        "forecasting": fc,
        "phase_12": p12,
        "elapsed_seconds": elapsed,
    }


if __name__ == "__main__":
    run_pipeline()
