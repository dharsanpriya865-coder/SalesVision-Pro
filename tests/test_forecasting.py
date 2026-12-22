"""Automated tests for chronological forecasting (src/forecasting.py)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from src.analysis_utils import check_dataframe_finite, load_analysis_data
from src.forecasting import (
    build_lag_features,
    build_monthly_sales_series,
    chronological_train_test_split,
    evaluate_forecast_models,
    run_forecasting_pipeline,
)


@pytest.fixture(scope="module")
def cleaned_df() -> pd.DataFrame:
    return load_analysis_data()


def test_chronological_split_has_zero_overlap(cleaned_df: pd.DataFrame) -> None:
    monthly = build_monthly_sales_series(cleaned_df)
    assert len(monthly) == 48
    train, test = chronological_train_test_split(monthly, date_col="month_start", test_periods=12)
    assert len(train) == 36
    assert len(test) == 12
    assert train["month_start"].max() < test["month_start"].min()
    assert train["year_month"].iloc[-1] == "2016-12"
    assert test["year_month"].iloc[0] == "2017-01"


def test_lag_features_never_use_current_or_future_sales(cleaned_df: pd.DataFrame) -> None:
    monthly = build_monthly_sales_series(cleaned_df)
    feats = build_lag_features(monthly)
    # Row 12 must reference strictly earlier months (11, 10, 9, 0)
    assert np.isclose(feats.loc[12, "lag_1"], monthly.loc[11, "sales"])
    assert np.isclose(feats.loc[12, "lag_2"], monthly.loc[10, "sales"])
    assert np.isclose(feats.loc[12, "lag_3"], monthly.loc[9, "sales"])
    assert np.isclose(feats.loc[12, "lag_12"], monthly.loc[0, "sales"])
    assert np.isclose(feats.loc[12, "rolling_mean_3"], monthly.loc[9:11, "sales"].mean())
    # Perturbing the final month must NOT alter any feature of earlier months
    perturbed = monthly.copy()
    perturbed.loc[len(perturbed) - 1, "sales"] *= 10.0
    feats_p = build_lag_features(perturbed)
    pd.testing.assert_frame_equal(feats.iloc[:-1], feats_p.iloc[:-1])


def test_evaluate_forecast_models_returns_mae_rmse(cleaned_df: pd.DataFrame) -> None:
    monthly = build_monthly_sales_series(cleaned_df)
    comp, preds, meta = evaluate_forecast_models(monthly, test_months=12, random_state=42)
    assert len(comp) == 5
    assert {"model", "mae_usd", "rmse_usd"}.issubset(comp.columns)
    assert (comp["mae_usd"] >= 0).all()
    assert (comp["rmse_usd"] >= comp["mae_usd"]).all()
    assert not check_dataframe_finite(comp)
    assert not check_dataframe_finite(preds)
    assert meta["train_end"] < meta["test_start"]
    assert len(preds) == 12


def test_forecasting_pipeline_outputs_and_errors(cleaned_df: pd.DataFrame, tmp_path: Path) -> None:
    res = run_forecasting_pipeline(
        df=cleaned_df,
        reports_dir=tmp_path / "reports",
        charts_dir=tmp_path / "charts",
    )
    for path in list(res["report_paths"].values()) + list(res["chart_paths"].values()):
        assert path.exists() and path.stat().st_size > 0
    with Image.open(res["chart_paths"]["monthly_sales_forecast_comparison"]) as im:
        im.verify()

    with pytest.raises(ValueError, match="Insufficient periods"):
        chronological_train_test_split(build_monthly_sales_series(cleaned_df).head(5), test_periods=12)
