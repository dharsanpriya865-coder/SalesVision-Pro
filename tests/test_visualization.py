"""Automated tests for Phase 12: src/visualization.py."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
from PIL import Image

from src.analysis_utils import load_analysis_data
from src.visualization import run_visualization_pipeline, validate_and_catalog_charts


@pytest.fixture(scope="module")
def cleaned_df() -> pd.DataFrame:
    return load_analysis_data()


def test_visualization_pipeline_generates_valid_dashboards(
    cleaned_df: pd.DataFrame, tmp_path: Path
) -> None:
    charts_root = tmp_path / "charts"
    dashboards_dir = charts_root / "dashboards"
    res = run_visualization_pipeline(
        df=cleaned_df.head(250),
        dashboards_dir=dashboards_dir,
        charts_root=charts_root,
        catalog_path=tmp_path / "visualization_catalog.csv",
        summary_path=tmp_path / "visualization_summary.txt",
    )

    assert len(res["dashboard_paths"]) == 4
    for path in res["dashboard_paths"].values():
        assert path.exists() and path.stat().st_size > 0
        with Image.open(path) as im:
            im.verify()

    catalog = res["catalog"]
    assert len(catalog) == 4
    assert (catalog["pillow_status"] == "valid").all()
    assert (catalog["width_px"] > 0).all()
    assert (catalog["height_px"] > 0).all()
    assert res["report_paths"]["visualization_catalog"].exists()
    assert res["report_paths"]["visualization_summary"].exists()


def test_validate_and_catalog_detects_corrupt_png(tmp_path: Path) -> None:
    bad_png = tmp_path / "corrupt.png"
    bad_png.write_bytes(b"not a valid png file")
    cat = validate_and_catalog_charts(charts_root=tmp_path, base_root=tmp_path)
    assert len(cat) == 1
    assert cat.loc[0, "pillow_status"].startswith("invalid")
