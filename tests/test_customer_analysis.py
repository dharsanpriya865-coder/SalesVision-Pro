"""Automated tests for Phase 9: src/customer_analysis.py."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.analysis_utils import check_dataframe_finite, load_analysis_data
from src.customer_analysis import (
    _score_quintile,
    compute_customer_loss_transactions,
    compute_customer_metrics,
    compute_rfm_segmentation,
    run_customer_analysis_pipeline,
)


@pytest.fixture(scope="module")
def cleaned_df() -> pd.DataFrame:
    return load_analysis_data()


def test_score_quintile_handles_ties_and_tiny_inputs() -> None:
    tied = pd.Series([5, 5, 5, 5, 5, 5, 5])
    scores = _score_quintile(tied, ascending_score=True)
    assert scores.between(1, 5).all()
    assert len(scores) == len(tied)

    tiny = pd.Series([10, 20, 30])
    tiny_scores = _score_quintile(tiny, ascending_score=True)
    assert tiny_scores.between(1, 5).all()
    assert tiny_scores.iloc[2] >= tiny_scores.iloc[0]

    single = _score_quintile(pd.Series([42]))
    assert single.iloc[0] == 3


def test_customer_metrics_reconciliation(cleaned_df: pd.DataFrame) -> None:
    cust_df = compute_customer_metrics(cleaned_df)
    assert len(cust_df) == 793
    assert np.isclose(cust_df["total_sales"].sum(), cleaned_df["Sales"].sum(), atol=5.0)
    assert np.isclose(cust_df["total_profit"].sum(), cleaned_df["Profit"].sum(), atol=5.0)
    assert (cust_df["orders"] >= 1).all()
    assert not check_dataframe_finite(cust_df)


def test_rfm_segmentation_scores_and_snapshot(cleaned_df: pd.DataFrame) -> None:
    rfm, seg_summary, ref_date = compute_rfm_segmentation(cleaned_df)
    assert ref_date == pd.Timestamp("2017-12-31")
    assert len(rfm) == 793
    assert rfm["r_score"].between(1, 5).all()
    assert rfm["f_score"].between(1, 5).all()
    assert rfm["m_score"].between(1, 5).all()
    assert rfm["rfm_total_score"].between(3, 15).all()
    assert (rfm["recency_days"] >= 1).all()
    assert rfm["rfm_segment"].notna().all()
    assert seg_summary["customer_count"].sum() == 793
    assert np.isclose(seg_summary["sales_share_pct"].sum(), 100.0, atol=0.1)
    assert not check_dataframe_finite(seg_summary)


def test_rfm_recency_direction_correct(cleaned_df: pd.DataFrame) -> None:
    rfm, _, _ = compute_rfm_segmentation(cleaned_df)
    most_recent = rfm.loc[rfm["recency_days"].idxmin()]
    oldest = rfm.loc[rfm["recency_days"].idxmax()]
    assert most_recent["r_score"] == 5
    assert oldest["r_score"] == 1


def test_customer_loss_transactions_summary(cleaned_df: pd.DataFrame) -> None:
    losses = compute_customer_loss_transactions(cleaned_df)
    assert not losses.empty
    assert (losses["total_loss_profit"] < 0).all()
    assert losses["total_loss_profit"].is_monotonic_increasing


def test_customer_pipeline_outputs_created(cleaned_df: pd.DataFrame, tmp_path: Path) -> None:
    res = run_customer_analysis_pipeline(
        df=cleaned_df.head(150),
        reports_dir=tmp_path / "reports",
        charts_dir=tmp_path / "charts",
    )
    assert len(res["report_paths"]) == 7
    assert len(res["chart_paths"]) == 5
    for path in list(res["report_paths"].values()) + list(res["chart_paths"].values()):
        assert path.exists() and path.stat().st_size > 0
