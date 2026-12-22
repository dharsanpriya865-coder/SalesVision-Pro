"""Automated tests for Phase 10: src/city_analysis.py."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.analysis_utils import check_dataframe_finite, load_analysis_data
from src.city_analysis import (
    compute_city_performance,
    compute_homonymous_city_collisions,
    compute_state_region_comparison,
    run_city_analysis_pipeline,
)


@pytest.fixture(scope="module")
def cleaned_df() -> pd.DataFrame:
    return load_analysis_data()


def test_city_keyed_by_city_state_prevents_collisions(cleaned_df: pd.DataFrame) -> None:
    city_df = compute_city_performance(cleaned_df)
    collisions = compute_homonymous_city_collisions(cleaned_df)
    assert len(city_df) == 604
    assert city_df["city_state"].is_unique
    assert len(collisions) == 57
    assert {"Columbia", "Springfield"}.issubset(set(collisions["City"]))
    assert np.isclose(city_df["total_sales"].sum(), cleaned_df["Sales"].sum(), atol=5.0)
    assert not check_dataframe_finite(city_df)


def test_state_region_comparison_reconciliation(cleaned_df: pd.DataFrame) -> None:
    state_df = compute_state_region_comparison(cleaned_df)
    assert len(state_df) == 49
    assert state_df["Region"].nunique() == 4
    assert np.isclose(state_df["total_sales"].sum(), cleaned_df["Sales"].sum(), atol=0.5)
    assert not check_dataframe_finite(state_df)


def test_city_pipeline_rejects_empty_and_bad_data(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="empty"):
        run_city_analysis_pipeline(
            df=pd.DataFrame(), reports_dir=tmp_path, charts_dir=tmp_path
        )
    with pytest.raises(ValueError, match="Missing required column"):
        run_city_analysis_pipeline(
            df=pd.DataFrame({"City": ["Austin"]}), reports_dir=tmp_path, charts_dir=tmp_path
        )


def test_city_pipeline_outputs_created(cleaned_df: pd.DataFrame, tmp_path: Path) -> None:
    res = run_city_analysis_pipeline(
        df=cleaned_df.head(150),
        reports_dir=tmp_path / "reports",
        charts_dir=tmp_path / "charts",
    )
    assert len(res["report_paths"]) == 8
    assert len(res["chart_paths"]) == 5
    for path in list(res["report_paths"].values()) + list(res["chart_paths"].values()):
        assert path.exists() and path.stat().st_size > 0
    # Confirm no fabricated coordinate columns exist
    for coord_col in ("lat", "lon", "latitude", "longitude"):
        assert coord_col not in {c.lower() for c in res["cities"].columns}
