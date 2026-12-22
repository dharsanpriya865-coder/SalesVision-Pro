"""End-to-end regression tests for the complete main.py pipeline."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd

import main as pipeline_main
from src.data_loader import DEFAULT_RAW_DATA_PATH

EXPECTED_RAW_SHA256 = "58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97"
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_complete_pipeline_runs_and_preserves_raw_checksum() -> None:
    summary = pipeline_main.run_pipeline()
    assert summary["raw_shape"] == (9994, 21)
    assert summary["cleaned_shape"] == (9993, 21)
    assert summary["preprocessed_shape"] == (9993, 28)
    assert summary["elapsed_seconds"] > 0

    # Raw dataset remains completely unchanged
    sha = hashlib.sha256(DEFAULT_RAW_DATA_PATH.read_bytes()).hexdigest()
    assert sha == EXPECTED_RAW_SHA256

    # Key outputs from Phases 11, Forecasting, and 12 exist and are valid
    assert (PROJECT_ROOT / "outputs" / "reports" / "business_insights.txt").exists()
    assert (PROJECT_ROOT / "outputs" / "reports" / "forecasting" / "forecast_model_comparison.csv").exists()
    assert (PROJECT_ROOT / "outputs" / "reports" / "visualization_catalog.csv").exists()
    cat = pd.read_csv(PROJECT_ROOT / "outputs" / "reports" / "visualization_catalog.csv")
    assert len(cat) >= 35
    assert (cat["pillow_status"] == "valid").all()

    # Privacy check: data_overview.txt must NOT leak local Windows user path
    overview = (PROJECT_ROOT / "outputs" / "reports" / "data_overview.txt").read_text(encoding="utf-8")
    assert "C:\\Users\\" not in overview
    assert "data/raw/Sample_Superstore.csv" in overview
