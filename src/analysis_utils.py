"""Shared utilities for Phases 6-10 analytical modules.

Centralizes dataset loading, schema/type validation, safe financial calculations,
and non-interactive Matplotlib/Seaborn chart rendering so analytical modules avoid
duplicating boilerplate logic.
"""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

import matplotlib

# Ensure non-interactive rendering for automated/headless execution and tests.
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.data_cleaning import DEFAULT_CLEANED_DATA_PATH
from src.data_loader import REQUIRED_COLUMNS, validate_required_columns
from src.data_preprocessing import load_cleaned_data

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CHARTS_ROOT = PROJECT_ROOT / "outputs" / "charts"
DEFAULT_REPORTS_ROOT = PROJECT_ROOT / "outputs" / "reports"

PALETTE_PRIMARY = "#1f4e79"
PALETTE_SECONDARY = "#2e8b57"
PALETTE_LOSS = "#c0392b"
PALETTE_ACCENT = "#e67e22"
PALETTE_MUTED = "#7f8c8d"


def setup_plot_style() -> None:
    """Apply a consistent, readable Seaborn/Matplotlib theme across charts."""
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update(
        {
            "figure.dpi": 120,
            "savefig.dpi": 150,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.titleweight": "bold",
            "axes.titlesize": 12,
            "axes.labelsize": 10,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "font.family": "DejaVu Sans",
        }
    )


def save_figure(fig: plt.Figure, output_path: str | Path) -> Path:
    """Save a Matplotlib figure tightly and always close it to free memory."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fig.tight_layout()
        fig.savefig(path, bbox_inches="tight", facecolor="white")
    finally:
        plt.close(fig)
    return path


def safe_profit_margin(
    profit: pd.Series | np.ndarray | float,
    sales: pd.Series | np.ndarray | float,
) -> np.ndarray:
    """Compute percentage profit margin ``(profit / sales) * 100`` safely.

    Returns ``np.nan`` wherever ``sales == 0`` or non-finite to prevent ``inf``.
    """
    profit_arr = np.asarray(profit, dtype="float64")
    sales_arr = np.asarray(sales, dtype="float64")
    out = np.full(np.broadcast(profit_arr, sales_arr).shape, np.nan, dtype="float64")
    valid = np.isfinite(profit_arr) & np.isfinite(sales_arr) & (sales_arr != 0.0)
    np.divide(profit_arr, sales_arr, out=out, where=valid)
    out *= 100.0
    return out


def safe_pct_change(series: pd.Series) -> pd.Series:
    """Compute period-over-period percentage growth safely without ``inf``."""
    prev = series.shift(1)
    curr = series.astype("float64")
    prev_f = prev.astype("float64")
    result = pd.Series(np.nan, index=series.index, dtype="float64")
    valid = prev_f.notna() & curr.notna() & (prev_f != 0.0)
    result.loc[valid] = ((curr.loc[valid] - prev_f.loc[valid]) / prev_f.loc[valid].abs()) * 100.0
    return result


def validate_analysis_df(
    df: pd.DataFrame,
    required_columns: Sequence[str] = REQUIRED_COLUMNS,
) -> pd.DataFrame:
    """Validate and return a safe copy of an analytical DataFrame.

    Ensures ``Order Date`` / ``Ship Date`` are datetime (when present) and numeric
    core columns are numeric without mutating the caller's DataFrame.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"df must be a pandas DataFrame, got {type(df).__name__}.")
    if df.empty:
        raise ValueError("Input DataFrame is empty; cannot perform analysis.")

    validate_required_columns(df, required_columns)
    out = df.copy(deep=True)

    for col in ("Order Date", "Ship Date"):
        if col in out.columns and not pd.api.types.is_datetime64_any_dtype(out[col]):
            parsed = pd.to_datetime(out[col], errors="coerce")
            if parsed.isna().any() and out[col].notna().any():
                bad_count = int((out[col].notna() & parsed.isna()).sum())
                if bad_count > 0:
                    raise ValueError(f"Column '{col}' contains {bad_count} unparseable date(s).")
            out[col] = parsed

    for col in ("Sales", "Profit", "Quantity", "Discount"):
        if col in out.columns:
            if not pd.api.types.is_numeric_dtype(out[col]):
                converted = pd.to_numeric(out[col], errors="coerce")
                bad_num = int((out[col].notna() & converted.isna()).sum())
                if bad_num > 0:
                    raise ValueError(
                        f"Column '{col}' contains {bad_num} non-numeric value(s)."
                    )
                out[col] = converted

    if "Postal Code" in out.columns:
        out["Postal Code"] = out["Postal Code"].astype(str).str.strip().str.zfill(5)

    return out


def prepare_time_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure calendar period helper columns exist on a validated DataFrame copy."""
    out = df.copy()
    if "Order Date" not in out.columns:
        raise ValueError("Missing required column 'Order Date'.")
    dt = out["Order Date"].dt
    out["Order Year"] = dt.year.astype("int64")
    out["Month Number"] = dt.month.astype("int64")
    out["Order Month"] = dt.month_name()
    out["Quarter"] = "Q" + dt.quarter.astype(str)
    out["Year-Quarter"] = out["Order Year"].astype(str) + "-" + out["Quarter"]
    out["Year-Month"] = out["Order Date"].dt.to_period("M").astype(str)
    return out


def load_analysis_data(
    file_path: str | Path = DEFAULT_CLEANED_DATA_PATH,
) -> pd.DataFrame:
    """Load and validate the Phase 4 cleaned dataset for business analysis."""
    df = load_cleaned_data(file_path=file_path)
    return validate_analysis_df(df, REQUIRED_COLUMNS)


def format_currency(value: float) -> str:
    """Format a monetary figure with sign and thousands separators."""
    if pd.isna(value):
        return "N/A"
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(float(value)):,.2f}"


def check_dataframe_finite(df: pd.DataFrame, allow_nan_cols: Sequence[str] = ()) -> list[str]:
    """Return a list of numeric columns containing unexpected ``inf`` or ``NaN`` values."""
    issues: list[str] = []
    allowed = set(allow_nan_cols)
    for col in df.select_dtypes(include=["number"]).columns:
        arr = df[col].to_numpy(dtype="float64", na_value=np.nan)
        if np.isinf(arr).any():
            issues.append(f"{col}: contains infinite values")
        if col not in allowed and np.isnan(arr).any():
            issues.append(f"{col}: contains {int(np.isnan(arr).sum())} NaN value(s)")
    return issues
