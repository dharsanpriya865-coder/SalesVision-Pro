"""Part 2 QA regression tests: notebook, CSV integrity, privacy, and Git hygiene."""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_notebook_valid_and_no_placeholders() -> None:
    nb_path = PROJECT_ROOT / "notebooks" / "SalesVision_Analysis.ipynb"
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    assert nb["nbformat"] == 4
    assert nb["nbformat_minor"] >= 5
    code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
    assert len(code_cells) == 12
    exec_counts = [c.get("execution_count") for c in code_cells]
    assert exec_counts == list(range(1, 13))
    for cell in code_cells:
        src = "".join(cell["source"]).strip()
        assert src, f"Empty code cell: {cell.get('id')}"
        assert "implementation pending" not in src.lower()
        assert "todo" not in src.lower()
        assert cell.get("outputs"), f"Missing executed output in cell: {cell.get('id')}"


def test_all_report_csvs_have_no_inf_or_unexpected_nans() -> None:
    allowed_nans = {
        "mom_sales_growth_pct",
        "mom_profit_growth_pct",
        "qoq_sales_growth_pct",
        "yoy_sales_growth_pct",
        "yoy_profit_growth_pct",
        "discount_profit_corr",
        "quantity_sales_corr",
        "old_value",
        "new_value",
    }
    csv_files = sorted((PROJECT_ROOT / "outputs" / "reports").rglob("*.csv"))
    assert len(csv_files) >= 48
    for p in csv_files:
        df = pd.read_csv(p)
        assert not df.empty, f"Empty CSV report: {p.name}"
        for col in df.select_dtypes(include=["number"]).columns:
            arr = df[col].to_numpy(dtype="float64", na_value=np.nan)
            assert not np.isinf(arr).any(), f"Infinite value in {p.name}::{col}"
            if col not in allowed_nans:
                assert not np.isnan(arr).any(), f"Unexpected NaN in {p.name}::{col}"


def test_gitignore_excludes_restricted_dataset_csvs() -> None:
    gi = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8")
    active_lines = {
        ln.strip() for ln in gi.splitlines() if ln.strip() and not ln.strip().startswith("#")
    }
    assert "data/raw/*.csv" in active_lines
    assert "data/processed/*.csv" in active_lines
    assert "outputs/cleaned_data/*.csv" in active_lines


def test_no_personal_paths_or_secrets_in_code_or_reports() -> None:
    patterns = (
        re.compile(r"C:\\Users\\", re.IGNORECASE),
        re.compile(r"AKIA[0-9A-Z]{16}"),
        re.compile(r"ghp_[A-Za-z0-9]{20,}"),
        re.compile(r"sk-[A-Za-z0-9]{20,}"),
        re.compile(r"(?i)api[_-]?key\s*=\s*['\"]"),
        re.compile(r"(?i)password\s*=\s*['\"]"),
    )
    for folder in ("src", "tests", "outputs/reports"):
        for p in (PROJECT_ROOT / folder).rglob("*"):
            if not p.is_file() or p.suffix.lower() not in {".py", ".txt", ".md", ".csv"}:
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore")
            for pat in patterns:
                assert not pat.search(txt), f"Pattern {pat.pattern} found in {p}"
