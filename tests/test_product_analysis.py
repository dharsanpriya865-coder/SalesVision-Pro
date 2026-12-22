"""Automated tests for Phase 8: src/product_analysis.py."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.analysis_utils import check_dataframe_finite, load_analysis_data
from src.product_analysis import (
    compute_category_subcategory_performance,
    compute_product_discount_quantity_analysis,
    compute_product_id_name_ambiguities,
    compute_product_performance,
    compute_product_rankings,
    run_product_analysis_pipeline,
)


@pytest.fixture(scope="module")
def cleaned_df() -> pd.DataFrame:
    return load_analysis_data()


def test_preserves_product_id_name_ambiguities(cleaned_df: pd.DataFrame) -> None:
    prod_df = compute_product_performance(cleaned_df)
    amb_df = compute_product_id_name_ambiguities(cleaned_df)
    # Must preserve all 1,894 distinct (Product ID, Product Name) pairs
    assert len(prod_df) == 1894
    assert np.isclose(prod_df["total_sales"].sum(), cleaned_df["Sales"].sum(), atol=10.0)
    assert (amb_df["ambiguity_type"] == "Product ID -> multiple Product Names").sum() == 32
    assert (amb_df["ambiguity_type"] == "Product Name -> multiple Product IDs").sum() == 16


def test_category_and_subcategory_tables(cleaned_df: pd.DataFrame) -> None:
    cat_df, sub_df = compute_category_subcategory_performance(cleaned_df)
    assert len(cat_df) == 3
    assert len(sub_df) == 17
    assert int(cat_df["unique_product_ids"].sum()) == 1862
    assert int(cat_df["unique_product_pairs"].sum()) == 1894
    assert np.isclose(cat_df["sales_share_pct"].sum(), 100.0, atol=0.1)
    assert not check_dataframe_finite(cat_df)
    assert not check_dataframe_finite(sub_df)


def test_product_rankings_ordering_and_loss_makers(cleaned_df: pd.DataFrame) -> None:
    prod_df = compute_product_performance(cleaned_df)
    rankings = compute_product_rankings(prod_df)

    assert len(rankings["top_10_sales"]) == 10
    assert len(rankings["bottom_10_sales"]) == 10
    assert len(rankings["top_10_profit"]) == 10
    assert len(rankings["bottom_10_profit"]) == 10
    assert rankings["top_10_sales"]["total_sales"].is_monotonic_decreasing
    assert rankings["bottom_10_sales"]["total_sales"].is_monotonic_increasing
    assert rankings["top_10_profit"]["total_profit"].is_monotonic_decreasing
    assert rankings["bottom_10_profit"]["total_profit"].is_monotonic_increasing
    assert (rankings["loss_making"]["total_profit"] < 0).all()
    assert not rankings["high_sales_low_profit"].empty


def test_discount_quantity_analysis_no_inf(cleaned_df: pd.DataFrame) -> None:
    dq = compute_product_discount_quantity_analysis(cleaned_df)
    assert len(dq) == 17
    assert not check_dataframe_finite(dq, allow_nan_cols=("discount_profit_corr", "quantity_sales_corr"))


def test_product_pipeline_handles_duplicates_and_outputs(
    cleaned_df: pd.DataFrame, tmp_path: Path
) -> None:
    res = run_product_analysis_pipeline(
        df=cleaned_df.head(150),
        reports_dir=tmp_path / "reports",
        charts_dir=tmp_path / "charts",
    )
    assert len(res["report_paths"]) == 12
    assert len(res["chart_paths"]) == 5
    for path in list(res["report_paths"].values()) + list(res["chart_paths"].values()):
        assert path.exists() and path.stat().st_size > 0
