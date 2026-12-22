"""Automated tests for the Streamlit web application (app.py & src/app_helpers.py)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src.app_helpers import (
    df_to_csv_bytes,
    filter_sales_data,
    get_kpi_dict,
    load_default_dataset,
    safe_forecast_horizon,
    text_to_bytes,
    validate_and_clean_uploaded_csv,
)
from src.data_loader import DEFAULT_RAW_DATA_PATH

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


class TestAppHelpers:
    """Unit tests for CSV upload validation, filtering, KPIs, and exports."""

    def test_load_default_dataset(self) -> None:
        df, label = load_default_dataset()
        assert df.shape == (9993, 21)
        assert "Superstore" in label
        assert (df["Postal Code"].str.len() == 5).all()

    def test_validate_and_clean_uploaded_real_cp1252_csv(self) -> None:
        raw_bytes = DEFAULT_RAW_DATA_PATH.read_bytes()
        cleaned, audit, metrics, enc = validate_and_clean_uploaded_csv(
            raw_bytes, "Sample_Superstore.csv"
        )
        assert enc == "cp1252"
        assert cleaned.shape == (9993, 21)
        assert metrics["removed_exact_duplicates"] == 1
        assert not audit.empty

    def test_validate_and_clean_uploaded_csv_errors(self) -> None:
        with pytest.raises(ValueError, match="empty"):
            validate_and_clean_uploaded_csv(b"", "empty.csv")
        with pytest.raises(ValueError, match="headers only"):
            validate_and_clean_uploaded_csv(b"Order ID,Sales\n", "headers.csv")
        with pytest.raises(ValueError, match="Missing required column"):
            validate_and_clean_uploaded_csv(b"Order ID,Sales\nO-1,10.0\n", "bad.csv")

    def test_filter_sales_data_combinations(self) -> None:
        df, _ = load_default_dataset()
        sub = filter_sales_data(
            df,
            date_range=(date(2017, 1, 1), date(2017, 12, 31)),
            regions=["West"],
            categories=["Technology"],
            segments=["Consumer"],
        )
        assert not sub.empty
        assert (sub["Order Date"].dt.year == 2017).all()
        assert (sub["Region"] == "West").all()
        assert (sub["Category"] == "Technology").all()
        assert (sub["Segment"] == "Consumer").all()

    def test_get_kpi_dict_reuses_sales_analysis(self) -> None:
        df, _ = load_default_dataset()
        kmap = get_kpi_dict(df)
        assert np.isclose(kmap["total_sales_usd"], df["Sales"].sum(), atol=0.05)
        assert np.isclose(kmap["total_profit_usd"], df["Profit"].sum(), atol=0.05)
        assert int(kmap["total_unique_orders"]) == 5009
        assert np.isclose(kmap["average_order_value_usd"], 458.56, atol=0.02)

    def test_safe_forecast_horizon_and_serializers(self) -> None:
        assert safe_forecast_horizon(12) is None
        assert safe_forecast_horizon(20) is None
        assert safe_forecast_horizon(48, default=12) == 12
        assert safe_forecast_horizon(24, default=12) == 6
        assert b"a,b" in df_to_csv_bytes(pd.DataFrame({"a": [1], "b": [2]}))
        assert text_to_bytes("SalesVision Pro") == b"SalesVision Pro"


class TestStreamlitAppPages:
    """Headless AppTest verification across every page and key control."""

    @pytest.mark.parametrize("page_name", ALL_PAGES)
    def test_every_page_renders_without_exception(self, page_name: str) -> None:
        at = AppTest.from_file(str(APP_PATH), default_timeout=30)
        at.run()
        assert not at.exception
        at.sidebar.radio[0].set_value(page_name).run()
        assert not at.exception, f"Exception on page '{page_name}': {at.exception}"

    def test_product_page_profit_ranking_toggle(self) -> None:
        at = AppTest.from_file(str(APP_PATH), default_timeout=30)
        at.run()
        at.sidebar.radio[0].set_value("Product Performance").run()
        assert not at.exception
        # Toggle product ranking radio from Sales to Profit
        at.radio[0].set_value("Profit").run()
        assert not at.exception

    def test_insights_page_renders_download_buttons(self) -> None:
        at = AppTest.from_file(str(APP_PATH), default_timeout=30)
        at.run()
        at.sidebar.radio[0].set_value("Insights & Reports").run()
        assert not at.exception
        assert len(at.get("download_button")) == 8

    def test_empty_filter_shows_graceful_warning(self) -> None:
        at = AppTest.from_file(str(APP_PATH), default_timeout=30)
        at.run()
        # Clearing all Regions yields 0 rows and displays a friendly warning without crashing
        at.sidebar.multiselect[0].set_value([]).run()
        assert not at.exception
        assert len(at.warning) >= 1
