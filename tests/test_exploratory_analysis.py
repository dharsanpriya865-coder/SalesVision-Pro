"""Automated tests for Phase 6: src/exploratory_analysis.py."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.analysis_utils import check_dataframe_finite, load_analysis_data
from src.exploratory_analysis import (
    compute_category_analysis,
    compute_correlation_analysis,
    compute_loss_overview,
    compute_monthly_trend,
    compute_segment_region_summary,
    compute_statistical_summary,
    detect_outliers_iqr_zscore,
    run_eda_pipeline,
)


@pytest.fixture(scope="module")
def cleaned_df() -> pd.DataFrame:
    return load_analysis_data()


def test_statistical_summary_and_no_infs(cleaned_df: pd.DataFrame) -> None:
    stats = compute_statistical_summary(cleaned_df)
    assert list(stats["column"]) == ["Sales", "Profit", "Quantity", "Discount"]
    assert (stats["count"] == len(cleaned_df)).all()
    assert not check_dataframe_finite(stats)


def test_correlation_analysis_bounds_and_diagonal(cleaned_df: pd.DataFrame) -> None:
    corr = compute_correlation_analysis(cleaned_df)
    assert len(corr) == 16
    diag = corr[corr["feature_x"] == corr["feature_y"]]
    assert np.allclose(diag["pearson_r"], 1.0)
    assert np.allclose(diag["spearman_rho"], 1.0)
    assert corr["pearson_r"].between(-1.0, 1.0).all()
    # Discount should negatively correlate with Profit in Superstore
    dp = corr.loc[(corr["feature_x"] == "Discount") & (corr["feature_y"] == "Profit"), "pearson_r"].iloc[0]
    assert dp < 0


def test_outlier_detection_structure(cleaned_df: pd.DataFrame) -> None:
    outliers = detect_outliers_iqr_zscore(cleaned_df)
    assert len(outliers) == 4
    assert (outliers["total_records"] == len(cleaned_df)).all()
    assert (outliers["iqr_total_outliers"] >= 0).all()
    assert (outliers["zscore_outliers_abs_gt_3"] >= 0).all()


def test_category_segment_region_reconciliation(cleaned_df: pd.DataFrame) -> None:
    cat_df = compute_category_analysis(cleaned_df)
    seg_df, reg_df = compute_segment_region_summary(cleaned_df)
    assert len(cat_df) == 17
    assert np.isclose(cat_df["total_sales"].sum(), cleaned_df["Sales"].sum(), atol=0.5)
    assert np.isclose(seg_df["total_sales"].sum(), cleaned_df["Sales"].sum(), atol=0.1)
    assert np.isclose(reg_df["total_sales"].sum(), cleaned_df["Sales"].sum(), atol=0.1)


def test_monthly_trend_chronology_and_growth(cleaned_df: pd.DataFrame) -> None:
    monthly = compute_monthly_trend(cleaned_df)
    assert len(monthly) == 48
    assert pd.isna(monthly.loc[0, "mom_sales_growth_pct"])
    assert monthly["Year-Month"].is_monotonic_increasing
    assert not check_dataframe_finite(monthly, allow_nan_cols=("mom_sales_growth_pct",))


def test_loss_overview_matches_cleaned_data(cleaned_df: pd.DataFrame) -> None:
    loss_info = compute_loss_overview(cleaned_df)
    assert loss_info["loss_row_count"] == int((cleaned_df["Profit"] < 0).sum())
    assert np.isclose(
        loss_info["total_loss_amount"],
        cleaned_df.loc[cleaned_df["Profit"] < 0, "Profit"].sum(),
        atol=0.05,
    )


def test_run_eda_pipeline_invalid_inputs(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="empty"):
        run_eda_pipeline(df=pd.DataFrame(), reports_dir=tmp_path, charts_dir=tmp_path)
    with pytest.raises(TypeError):
        run_eda_pipeline(df="bad-input", reports_dir=tmp_path, charts_dir=tmp_path)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="Missing required column"):
        run_eda_pipeline(df=pd.DataFrame({"Sales": [10]}), reports_dir=tmp_path, charts_dir=tmp_path)


def test_run_eda_pipeline_generates_outputs(cleaned_df: pd.DataFrame, tmp_path: Path) -> None:
    res = run_eda_pipeline(
        df=cleaned_df.head(120),
        reports_dir=tmp_path / "reports",
        charts_dir=tmp_path / "charts",
    )
    assert len(res["report_paths"]) == 5
    assert len(res["chart_paths"]) == 6
    for path in list(res["report_paths"].values()) + list(res["chart_paths"].values()):
        assert path.exists() and path.stat().st_size > 0
