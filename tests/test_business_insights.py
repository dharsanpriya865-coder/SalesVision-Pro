"""Automated tests for Phase 11: src/business_insights.py."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from src.analysis_utils import check_dataframe_finite, load_analysis_data
from src.business_insights import (
    compute_discount_band_summary,
    run_business_insights_pipeline,
)


@pytest.fixture(scope="module")
def cleaned_df() -> pd.DataFrame:
    return load_analysis_data()


def test_discount_band_summary_reconciles(cleaned_df: pd.DataFrame) -> None:
    bands = compute_discount_band_summary(cleaned_df)
    assert len(bands) == 4
    assert bands["line_items"].sum() == len(cleaned_df)
    assert np.isclose(bands["total_sales"].sum(), cleaned_df["Sales"].sum(), atol=0.5)
    assert np.isclose(bands["total_profit"].sum(), cleaned_df["Profit"].sum(), atol=0.5)
    assert not check_dataframe_finite(bands)
    # 0% discount should have 0% loss rate in Superstore
    zero_row = bands.loc[bands["discount_band"] == "0% (No Discount)"].iloc[0]
    assert zero_row["loss_rate_pct"] == 0.0
    # Deep discounts (>40%) should show negative net profit
    deep_row = bands.loc[bands["discount_band"] == ">40% (Deep)"].iloc[0]
    assert deep_row["total_profit"] < 0


def test_business_insights_full_real_outputs(cleaned_df: pd.DataFrame, tmp_path: Path) -> None:
    res = run_business_insights_pipeline(
        df=cleaned_df,
        reports_dir=tmp_path / "reports",
        charts_dir=tmp_path / "charts",
    )

    assert len(res["report_paths"]) == 4
    assert len(res["chart_paths"]) == 4
    for path in list(res["report_paths"].values()) + list(res["chart_paths"].values()):
        assert path.exists() and path.stat().st_size > 0

    for chart_path in res["chart_paths"].values():
        with Image.open(chart_path) as im:
            im.verify()

    kpi_df = res["kpi_summary"]
    risks_df = res["business_risks"]
    recs_df = res["business_recommendations"]

    assert not check_dataframe_finite(kpi_df)
    assert not check_dataframe_finite(risks_df)
    assert len(risks_df) >= 7
    assert len(recs_df) >= 7
    assert set(recs_df["linked_risk_id"]).issubset(set(risks_df["risk_id"]))

    kmap = dict(zip(kpi_df["metric"], kpi_df["value"]))
    assert np.isclose(kmap["total_sales_usd"], cleaned_df["Sales"].sum(), atol=0.05)
    assert np.isclose(kmap["total_profit_usd"], cleaned_df["Profit"].sum(), atol=0.05)
    assert int(kmap["loss_making_products"]) == 304
    assert int(kmap["loss_making_cities"]) == 138
    assert int(kmap["unique_customers"]) == 793


def test_business_insights_rejects_invalid_inputs(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="empty"):
        run_business_insights_pipeline(
            df=pd.DataFrame(), reports_dir=tmp_path, charts_dir=tmp_path
        )
    with pytest.raises(TypeError):
        run_business_insights_pipeline(
            df="not-a-df", reports_dir=tmp_path, charts_dir=tmp_path  # type: ignore[arg-type]
        )
    with pytest.raises(ValueError, match="Missing required column"):
        run_business_insights_pipeline(
            df=pd.DataFrame({"Sales": [10]}), reports_dir=tmp_path, charts_dir=tmp_path
        )
    with pytest.raises(FileNotFoundError):
        run_business_insights_pipeline(
            data_path=tmp_path / "missing.csv",
            reports_dir=tmp_path,
            charts_dir=tmp_path,
        )


def test_business_insights_does_not_mutate_input(cleaned_df: pd.DataFrame, tmp_path: Path) -> None:
    subset = cleaned_df.head(120).copy(deep=True)
    snapshot = subset.copy(deep=True)
    run_business_insights_pipeline(
        df=subset,
        reports_dir=tmp_path / "reports",
        charts_dir=tmp_path / "charts",
    )
    pd.testing.assert_frame_equal(subset, snapshot)


def test_business_insights_single_category_subset_no_index_error(
    cleaned_df: pd.DataFrame, tmp_path: Path
) -> None:
    """Regression test: single-category filtered input must not raise IndexError."""
    one_cat = cleaned_df[cleaned_df["Category"] == "Technology"].copy()
    res = run_business_insights_pipeline(
        df=one_cat,
        reports_dir=tmp_path / "reports",
        charts_dir=tmp_path / "charts",
    )
    assert len(res["chart_paths"]) == 4
    for path in res["chart_paths"].values():
        assert path.exists() and path.stat().st_size > 0
        with Image.open(path) as im:
            im.verify()
