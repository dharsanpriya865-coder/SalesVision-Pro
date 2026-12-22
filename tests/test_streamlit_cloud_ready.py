"""Tests verifying Streamlit Community Cloud readiness (no local CSVs)."""

from __future__ import annotations

from pathlib import Path
from unittest import mock

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src import app_helpers
from src.data_loader import REQUIRED_COLUMNS

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"
ALL_PAGES = (
    "Executive Overview",
    "Sales & Trends",
    "Product Performance",
    "Customer & RFM",
    "City & Regional",
    "Sales Forecasting",
    "Insights & Reports",
)


def test_generate_demo_dataset_schema_and_determinism() -> None:
    d1 = app_helpers.generate_demo_dataset(seed=42, months=48)
    d2 = app_helpers.generate_demo_dataset(seed=42, months=48)
    pd.testing.assert_frame_equal(d1, d2)
    assert list(d1.columns) == list(REQUIRED_COLUMNS)
    assert d1.isna().sum().sum() == 0
    assert (d1["Postal Code"].str.len() == 5).all()
    assert (d1["Profit"] < 0).any()
    assert (d1["Profit"] > 0).any()
    assert d1["Order Date"].dt.to_period("M").nunique() == 48
    # Distinct synthetic years so it cannot be confused with 2014-2017 Superstore
    assert d1["Order Date"].dt.year.min() == 2021
    assert d1["Order Date"].dt.year.max() == 2024


def test_load_default_dataset_falls_back_to_demo_when_csvs_absent(tmp_path: Path) -> None:
    missing_clean = tmp_path / "no_clean.csv"
    missing_raw = tmp_path / "no_raw.csv"
    df, label = app_helpers.load_default_dataset(
        cleaned_path=missing_clean, raw_path=missing_raw
    )
    assert label == app_helpers.DEMO_DATASET_LABEL
    assert not df.empty

    with pytest.raises(FileNotFoundError):
        app_helpers.load_default_dataset(
            cleaned_path=missing_clean, raw_path=missing_raw, allow_demo_fallback=False
        )


@pytest.mark.parametrize("page_name", ALL_PAGES)
def test_all_7_pages_work_in_cloud_demo_mode(page_name: str) -> None:
    """Simulate Streamlit Community Cloud where neither local CSV exists."""
    orig_exists = Path.exists

    def _cloud_exists(self: Path) -> bool:
        if self.name in {"superstore_cleaned.csv", "Sample_Superstore.csv"}:
            return False
        return orig_exists(self)

    import streamlit as st

    st.cache_data.clear()
    with mock.patch.object(Path, "exists", _cloud_exists):
        at = AppTest.from_file(str(APP_PATH), default_timeout=30)
        at.run()
        assert not at.exception, f"Initial exception on cloud demo: {at.exception}"
        # Demo Mode notice must be visibly displayed
        assert any("Demo Mode Active" in info.value for info in at.info)
        at.sidebar.radio[0].set_value(page_name).run()
        assert not at.exception, f"Cloud demo exception on '{page_name}': {at.exception}"
    st.cache_data.clear()
