"""Unit and UI integration tests for src/ui_components.py and redesigned Executive Overview."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import pytest
from streamlit.testing.v1 import AppTest

from src.app_helpers import load_default_dataset
from src.ui_components import apply_chart_theme, compute_yoy_kpi_deltas

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


class TestComputeYoYKpiDeltas:
    """Verify period-over-period KPI trends never fabricate growth percentages."""

    def test_real_dataset_consecutive_years_2017_vs_2016(self) -> None:
        df, _ = load_default_dataset()
        deltas = compute_yoy_kpi_deltas(df)
        assert set(deltas.keys()) == {"sales", "profit", "orders", "margin"}
        for key in ("sales", "profit", "orders", "margin"):
            assert deltas[key] is not None
            text, is_pos = deltas[key]
            assert "vs 2016" in text
            assert isinstance(is_pos, bool)
        # Verify exact sales growth 2017 vs 2016: (733215.26 - 609205.60) / 609205.60 ~ +20.4%
        sales_text, sales_pos = deltas["sales"]
        assert sales_pos is True
        assert sales_text.startswith("+20.4%")

    def test_empty_dataframe_returns_none_for_all_metrics(self) -> None:
        empty = pd.DataFrame(columns=["Order Date", "Order ID", "Sales", "Profit", "Quantity", "Discount"])
        deltas = compute_yoy_kpi_deltas(empty)
        assert deltas == {"sales": None, "profit": None, "orders": None, "margin": None}

    def test_missing_order_date_returns_none(self) -> None:
        df = pd.DataFrame({"Sales": [100.0], "Profit": [10.0]})
        assert compute_yoy_kpi_deltas(df) == {"sales": None, "profit": None, "orders": None, "margin": None}

    def test_single_year_returns_none(self) -> None:
        df, _ = load_default_dataset()
        single_year = df[df["Order Date"].dt.year == 2017].copy()
        assert compute_yoy_kpi_deltas(single_year) == {
            "sales": None,
            "profit": None,
            "orders": None,
            "margin": None,
        }

    def test_non_consecutive_years_returns_none(self) -> None:
        df, _ = load_default_dataset()
        gapped = df[df["Order Date"].dt.year.isin([2014, 2017])].copy()
        assert compute_yoy_kpi_deltas(gapped) == {
            "sales": None,
            "profit": None,
            "orders": None,
            "margin": None,
        }

    def test_zero_prior_denominator_returns_none_for_affected_metric(self) -> None:
        df = pd.DataFrame(
            {
                "Row ID": [1, 2],
                "Order Date": pd.to_datetime(["2022-05-01", "2023-05-01"]),
                "Order ID": ["O-1", "O-2"],
                "Customer ID": ["C-1", "C-2"],
                "Sales": [100.0, 200.0],
                "Profit": [0.0, 50.0],
                "Quantity": [1, 2],
                "Discount": [0.0, 0.0],
            }
        )
        deltas = compute_yoy_kpi_deltas(df)
        assert deltas["sales"] is not None
        assert deltas["profit"] is None
        assert deltas["orders"] is not None
        assert deltas["margin"] is not None


def test_apply_chart_theme_configures_layout() -> None:
    fig = go.Figure(go.Bar(x=["A", "B"], y=[10, 20]))
    themed = apply_chart_theme(fig, title="Test Chart", height=280, show_legend=False, yaxis_title="USD")
    assert themed.layout.height == 280
    assert themed.layout.showlegend is False
    assert themed.layout.title.text == "Test Chart"
    assert themed.layout.yaxis.title.text == "USD"
    assert "Inter" in themed.layout.font.family


def test_render_header_escapes_html_in_data_label(monkeypatch: pytest.MonkeyPatch) -> None:
    from src import ui_components

    captured: list[str] = []
    monkeypatch.setattr(ui_components.st, "markdown", lambda body, **_: captured.append(body))
    ui_components.render_header(
        "Overview",
        "Sub <tag>",
        "<script>alert(1)</script>.csv",
        42,
        is_demo=False,
    )
    assert len(captured) == 1
    assert "<script>" not in captured[0]
    assert "&lt;script&gt;alert(1)&lt;/script&gt;.csv" in captured[0]
    assert "Sub &lt;tag&gt;" in captured[0]


class TestExecutiveOverviewRedesignControls:
    """Verify interactive toggles added in the Executive Overview redesign."""

    def test_top_products_sales_profit_toggle(self) -> None:
        at = AppTest.from_file(str(APP_PATH), default_timeout=30)
        at.run()
        assert not at.exception
        # Executive Overview has a Profit/Sales radio toggle inside Top 10 Products card
        assert len(at.main.radio) == 1
        assert at.radio[0].label == "Metric"
        at.radio[0].set_value("Profit").run()
        assert not at.exception

    @pytest.mark.parametrize("granularity", ["Monthly", "Quarterly", "Yearly"])
    def test_trend_granularity_control(self, granularity: str) -> None:
        at = AppTest.from_file(str(APP_PATH), default_timeout=30)
        at.run()
        assert not at.exception
        seg = at.get("segmented_control")
        assert len(seg) >= 1
        seg[0].set_value(granularity).run()
        assert not at.exception
