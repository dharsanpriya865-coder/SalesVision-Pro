"""Automated tests for Phase 7: src/sales_analysis.py."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.analysis_utils import check_dataframe_finite, load_analysis_data, safe_profit_margin
from src.sales_analysis import (
    compute_best_worst_periods,
    compute_discount_quantity_impact,
    compute_sales_kpis,
    compute_time_sales_tables,
    run_sales_analysis_pipeline,
)


@pytest.fixture(scope="module")
def cleaned_df() -> pd.DataFrame:
    return load_analysis_data()


def test_safe_profit_margin_handles_zero_sales() -> None:
    margins = safe_profit_margin([10.0, 5.0, -2.0], [100.0, 0.0, 10.0])
    assert np.isclose(margins[0], 10.0)
    assert np.isnan(margins[1])
    assert np.isclose(margins[2], -20.0)


def test_sales_kpis_order_level_aov(cleaned_df: pd.DataFrame) -> None:
    kpis = compute_sales_kpis(cleaned_df)
    kmap = dict(zip(kpis["metric"], kpis["value"]))
    assert int(kmap["total_line_items"]) == 9993
    assert int(kmap["total_unique_orders"]) == 5009
    assert np.isclose(kmap["total_sales_usd"], cleaned_df["Sales"].sum(), atol=0.05)
    assert np.isclose(kmap["total_profit_usd"], cleaned_df["Profit"].sum(), atol=0.05)
    expected_aov = cleaned_df["Sales"].sum() / cleaned_df["Order ID"].nunique()
    assert np.isclose(kmap["average_order_value_usd"], expected_aov, atol=0.02)
    # Must NOT confuse AOV with line-item mean (~229.86)
    assert kmap["average_order_value_usd"] > cleaned_df["Sales"].mean() * 1.5


def test_time_sales_tables_reconcile(cleaned_df: pd.DataFrame) -> None:
    yearly, quarterly, monthly = compute_time_sales_tables(cleaned_df)
    assert list(yearly["Order Year"]) == [2014, 2015, 2016, 2017]
    assert len(quarterly) == 16
    assert len(monthly) == 48
    assert np.isclose(yearly["total_sales"].sum(), cleaned_df["Sales"].sum(), atol=0.1)
    assert np.isclose(quarterly["total_sales"].sum(), cleaned_df["Sales"].sum(), atol=0.2)
    assert np.isclose(monthly["total_sales"].sum(), cleaned_df["Sales"].sum(), atol=0.5)
    assert pd.isna(yearly.loc[0, "yoy_sales_growth_pct"])
    assert not check_dataframe_finite(yearly, allow_nan_cols=("yoy_sales_growth_pct", "yoy_profit_growth_pct"))


def test_discount_quantity_and_best_worst(cleaned_df: pd.DataFrame) -> None:
    disc_df, qty_df = compute_discount_quantity_impact(cleaned_df)
    assert np.isclose(disc_df["total_sales"].sum(), cleaned_df["Sales"].sum(), atol=0.2)
    assert np.isclose(qty_df["total_sales"].sum(), cleaned_df["Sales"].sum(), atol=0.2)
    assert not check_dataframe_finite(disc_df)
    assert not check_dataframe_finite(qty_df)

    yearly, quarterly, monthly = compute_time_sales_tables(cleaned_df)
    bw = compute_best_worst_periods(yearly, quarterly, monthly)
    assert len(bw) == 12
    assert set(bw["granularity"]) == {"year", "quarter", "month"}
    assert set(bw["rank_type"]) == {"best", "worst"}


def test_sales_pipeline_missing_and_invalid_inputs(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        run_sales_analysis_pipeline(
            data_path=tmp_path / "missing.csv",
            reports_dir=tmp_path / "reports",
            charts_dir=tmp_path / "charts",
        )
    bad = pd.DataFrame({"Order ID": ["O1"], "Sales": ["abc"]})
    with pytest.raises(ValueError, match="Missing required column"):
        run_sales_analysis_pipeline(df=bad, reports_dir=tmp_path, charts_dir=tmp_path)


def test_sales_pipeline_outputs_created(cleaned_df: pd.DataFrame, tmp_path: Path) -> None:
    res = run_sales_analysis_pipeline(
        df=cleaned_df.head(150),
        reports_dir=tmp_path / "reports",
        charts_dir=tmp_path / "charts",
    )
    assert len(res["report_paths"]) == 11
    assert len(res["chart_paths"]) == 5
    for path in list(res["report_paths"].values()) + list(res["chart_paths"].values()):
        assert path.exists() and path.stat().st_size > 0
