"""Cross-module edge-case regression tests covering uncovered scenarios."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd
import pytest

from src.analysis_utils import load_analysis_data
from src.business_insights import run_business_insights_pipeline
from src.city_analysis import run_city_analysis_pipeline
from src.customer_analysis import run_customer_analysis_pipeline
from src.exploratory_analysis import run_eda_pipeline
from src.forecasting import run_forecasting_pipeline
from src.product_analysis import run_product_analysis_pipeline
from src.sales_analysis import run_sales_analysis_pipeline
from src.visualization import run_visualization_pipeline

PipelineFn = Callable[[pd.DataFrame, Path], dict]


def _pipelines() -> list[tuple[str, PipelineFn]]:
    return [
        ("eda", lambda df, td: run_eda_pipeline(df=df, reports_dir=td / "r", charts_dir=td / "c")),
        ("sales", lambda df, td: run_sales_analysis_pipeline(df=df, reports_dir=td / "r", charts_dir=td / "c")),
        ("product", lambda df, td: run_product_analysis_pipeline(df=df, reports_dir=td / "r", charts_dir=td / "c")),
        ("customer", lambda df, td: run_customer_analysis_pipeline(df=df, reports_dir=td / "r", charts_dir=td / "c")),
        ("city", lambda df, td: run_city_analysis_pipeline(df=df, reports_dir=td / "r", charts_dir=td / "c")),
        ("business_insights", lambda df, td: run_business_insights_pipeline(df=df, reports_dir=td / "r", charts_dir=td / "c")),
        ("forecasting", lambda df, td: run_forecasting_pipeline(df=df, reports_dir=td / "r", charts_dir=td / "c")),
        (
            "visualization",
            lambda df, td: run_visualization_pipeline(
                df=df,
                dashboards_dir=td / "d",
                charts_root=td,
                catalog_path=td / "cat.csv",
                summary_path=td / "sum.txt",
            ),
        ),
    ]


@pytest.fixture(scope="module")
def cleaned_df() -> pd.DataFrame:
    return load_analysis_data()


@pytest.mark.parametrize(("name", "fn"), _pipelines())
def test_invalid_dates_raise_value_error(
    cleaned_df: pd.DataFrame, tmp_path: Path, name: str, fn: PipelineFn
) -> None:
    bad = cleaned_df.head(15).copy()
    bad["Order Date"] = "not-a-date"
    # Pandas emits a format-inference fallback UserWarning before our validator raises ValueError.
    with pytest.warns(UserWarning, match="Could not infer format"):
        with pytest.raises(ValueError, match="unparseable"):
            fn(bad, tmp_path / name)


@pytest.mark.parametrize(("name", "fn"), _pipelines())
def test_missing_file_raises_file_not_found(tmp_path: Path, name: str, fn: PipelineFn) -> None:
    missing = tmp_path / "does_not_exist.csv"
    call_map = {
        "eda": lambda: run_eda_pipeline(data_path=missing, reports_dir=tmp_path / "r", charts_dir=tmp_path / "c"),
        "sales": lambda: run_sales_analysis_pipeline(data_path=missing, reports_dir=tmp_path / "r", charts_dir=tmp_path / "c"),
        "product": lambda: run_product_analysis_pipeline(data_path=missing, reports_dir=tmp_path / "r", charts_dir=tmp_path / "c"),
        "customer": lambda: run_customer_analysis_pipeline(data_path=missing, reports_dir=tmp_path / "r", charts_dir=tmp_path / "c"),
        "city": lambda: run_city_analysis_pipeline(data_path=missing, reports_dir=tmp_path / "r", charts_dir=tmp_path / "c"),
        "business_insights": lambda: run_business_insights_pipeline(data_path=missing, reports_dir=tmp_path / "r", charts_dir=tmp_path / "c"),
        "forecasting": lambda: run_forecasting_pipeline(data_path=missing, reports_dir=tmp_path / "r", charts_dir=tmp_path / "c"),
        "visualization": lambda: run_visualization_pipeline(
            data_path=missing,
            dashboards_dir=tmp_path / "d",
            charts_root=tmp_path,
            catalog_path=tmp_path / "cat.csv",
            summary_path=tmp_path / "sum.txt",
        ),
    }
    with pytest.raises(FileNotFoundError):
        call_map[name]()


def test_business_insights_all_negative_profits_and_single_low_margin_category(
    cleaned_df: pd.DataFrame, tmp_path: Path
) -> None:
    neg_df = cleaned_df[cleaned_df["Category"] == "Furniture"].head(40).copy()
    neg_df["Profit"] = -np.abs(neg_df["Profit"]) - 5.0
    res = run_business_insights_pipeline(
        df=neg_df,
        reports_dir=tmp_path / "r",
        charts_dir=tmp_path / "c",
    )
    kmap = dict(zip(res["kpi_summary"]["metric"], res["kpi_summary"]["value"]))
    assert kmap["total_profit_usd"] < 0
    assert kmap["profit_margin_pct"] < 0
    assert len(res["chart_paths"]) == 4


def test_business_insights_and_eda_handle_null_optional_fields(
    cleaned_df: pd.DataFrame, tmp_path: Path
) -> None:
    subset = cleaned_df.head(50).copy()
    subset.loc[subset.index[0], "Product Name"] = None
    subset.loc[subset.index[1], "City"] = None
    subset.loc[subset.index[2], "Category"] = None
    subset.loc[subset.index[3], "Sales"] = np.nan
    eda_res = run_eda_pipeline(df=subset, reports_dir=tmp_path / "eda_r", charts_dir=tmp_path / "eda_c")
    bi_res = run_business_insights_pipeline(df=subset, reports_dir=tmp_path / "bi_r", charts_dir=tmp_path / "bi_c")
    assert len(eda_res["report_paths"]) == 5
    assert len(bi_res["report_paths"]) == 4


def test_single_row_dataset_supported_across_analytics_and_rejected_for_forecasting(
    cleaned_df: pd.DataFrame, tmp_path: Path
) -> None:
    one_row = cleaned_df.head(1).copy()
    run_eda_pipeline(df=one_row, reports_dir=tmp_path / "eda_r", charts_dir=tmp_path / "eda_c")
    run_sales_analysis_pipeline(df=one_row, reports_dir=tmp_path / "s_r", charts_dir=tmp_path / "s_c")
    run_product_analysis_pipeline(df=one_row, reports_dir=tmp_path / "p_r", charts_dir=tmp_path / "p_c")
    run_customer_analysis_pipeline(df=one_row, reports_dir=tmp_path / "cu_r", charts_dir=tmp_path / "cu_c")
    run_city_analysis_pipeline(df=one_row, reports_dir=tmp_path / "ci_r", charts_dir=tmp_path / "ci_c")
    run_business_insights_pipeline(df=one_row, reports_dir=tmp_path / "bi_r", charts_dir=tmp_path / "bi_c")
    with pytest.raises(ValueError, match="Not enough post-lag observations"):
        run_forecasting_pipeline(df=one_row, reports_dir=tmp_path / "f_r", charts_dir=tmp_path / "f_c")
