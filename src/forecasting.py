"""Chronological monthly sales forecasting with leak-free validation.

Remediates audit finding RA-06 by enforcing strict chronological train/test
separation (no random shuffling), constructing strictly lagged features that
never inspect the target month or future months, and evaluating baseline and
scikit-learn regression models on identical holdout periods using MAE and RMSE.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.analysis_utils import (
    DEFAULT_CHARTS_ROOT,
    DEFAULT_REPORTS_ROOT,
    PALETTE_ACCENT,
    PALETTE_LOSS,
    PALETTE_PRIMARY,
    PALETTE_SECONDARY,
    format_currency,
    load_analysis_data,
    save_figure,
    setup_plot_style,
    validate_analysis_df,
)
from src.data_cleaning import DEFAULT_CLEANED_DATA_PATH

DEFAULT_FORECAST_REPORTS_DIR = DEFAULT_REPORTS_ROOT / "forecasting"
DEFAULT_FORECAST_CHARTS_DIR = DEFAULT_CHARTS_ROOT / "forecasting"
FEATURE_COLUMNS: tuple[str, ...] = (
    "lag_1",
    "lag_2",
    "lag_3",
    "lag_12",
    "rolling_mean_3",
    "month_sin",
    "month_cos",
    "time_idx",
)


def build_monthly_sales_series(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate line-item transactions into a complete chronological monthly series."""
    tmp = df[["Order Date", "Sales", "Profit"]].copy()
    tmp["period"] = tmp["Order Date"].dt.to_period("M")
    monthly = (
        tmp.groupby("period", as_index=False)
        .agg(sales=("Sales", "sum"), profit=("Profit", "sum"))
        .sort_values("period")
    )
    if monthly.empty:
        raise ValueError("Cannot build monthly series from empty data.")

    full_range = pd.period_range(monthly["period"].min(), monthly["period"].max(), freq="M")
    monthly = (
        monthly.set_index("period")
        .reindex(full_range, fill_value=0.0)
        .rename_axis("period")
        .reset_index()
    )
    monthly["month_start"] = monthly["period"].dt.to_timestamp()
    monthly["year_month"] = monthly["period"].astype(str)
    monthly["month_num"] = monthly["month_start"].dt.month.astype("int64")
    monthly["time_idx"] = np.arange(len(monthly), dtype="int64")
    return monthly[["year_month", "month_start", "month_num", "time_idx", "sales", "profit"]]


def build_lag_features(monthly_df: pd.DataFrame) -> pd.DataFrame:
    """Construct strictly causal lag, rolling, and cyclical calendar features.

    Every lagged and rolling feature uses ``shift(>=1)`` so month ``t`` only
    observes sales strictly prior to month ``t`` (preventing future-data leakage).
    """
    out = monthly_df.copy().sort_values("month_start").reset_index(drop=True)
    s = out["sales"].astype("float64")
    out["lag_1"] = s.shift(1)
    out["lag_2"] = s.shift(2)
    out["lag_3"] = s.shift(3)
    out["lag_12"] = s.shift(12)
    out["rolling_mean_3"] = s.shift(1).rolling(window=3, min_periods=3).mean()
    out["month_sin"] = np.sin(2.0 * np.pi * out["month_num"] / 12.0)
    out["month_cos"] = np.cos(2.0 * np.pi * out["month_num"] / 12.0)
    return out


def chronological_train_test_split(
    df: pd.DataFrame,
    date_col: str = "month_start",
    test_periods: int = 12,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split a time-ordered DataFrame strictly chronologically without shuffling.

    Raises ``ValueError`` if there are insufficient rows or if temporal ordering
    between train and test is violated.
    """
    if test_periods <= 0:
        raise ValueError("test_periods must be a positive integer.")
    if date_col not in df.columns:
        raise ValueError(f"Date column '{date_col}' not found in DataFrame.")
    ordered = df.sort_values(date_col).reset_index(drop=True)
    if len(ordered) <= test_periods:
        raise ValueError(
            f"Insufficient periods ({len(ordered)}) for test_periods={test_periods}."
        )
    split_idx = len(ordered) - test_periods
    train = ordered.iloc[:split_idx].copy().reset_index(drop=True)
    test = ordered.iloc[split_idx:].copy().reset_index(drop=True)

    if train[date_col].max() >= test[date_col].min():
        raise ValueError(
            "Chronological separation violated: train end date must precede test start date."
        )
    return train, test


def evaluate_forecast_models(
    monthly_df: pd.DataFrame,
    test_months: int = 12,
    random_state: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Train and evaluate baseline and ML forecasting models on a chronological holdout.

    Validation protocol:
    - One-step-ahead holdout over the final ``test_months`` (default: 2017-01..2017-12).
    - Feature rows require 12 prior months of history for ``lag_12``.
    - ML models are fit strictly on training rows (``< test_start``) and evaluated
      on holdout rows (``>= test_start``) using MAE and RMSE.
    """
    feat_df = build_lag_features(monthly_df)
    model_ready = feat_df.dropna(subset=list(FEATURE_COLUMNS)).reset_index(drop=True)
    if len(model_ready) <= test_months:
        raise ValueError(
            f"Not enough post-lag observations ({len(model_ready)}) for test_months={test_months}. "
            "Need more than 12 + test_months monthly records."
        )

    train_df, test_df = chronological_train_test_split(
        model_ready, date_col="month_start", test_periods=test_months
    )
    y_train = train_df["sales"].to_numpy(dtype="float64")
    y_test = test_df["sales"].to_numpy(dtype="float64")

    predictions: dict[str, np.ndarray] = {
        "Naive (Last Month)": test_df["lag_1"].to_numpy(dtype="float64"),
        "Seasonal Naive (Lag 12)": test_df["lag_12"].to_numpy(dtype="float64"),
        "3-Month Moving Average": test_df["rolling_mean_3"].to_numpy(dtype="float64"),
    }

    X_train = train_df[list(FEATURE_COLUMNS)].to_numpy(dtype="float64")
    X_test = test_df[list(FEATURE_COLUMNS)].to_numpy(dtype="float64")

    ridge = Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            ("model", Ridge(alpha=1.0)),
        ]
    )
    ridge.fit(X_train, y_train)
    predictions["Ridge Regression (Lag + Calendar)"] = ridge.predict(X_test)

    rf = RandomForestRegressor(
        n_estimators=200,
        max_depth=4,
        random_state=random_state,
    )
    rf.fit(X_train, y_train)
    predictions["Random Forest (Lag + Calendar)"] = rf.predict(X_test)

    metric_rows = []
    pred_frame = test_df[["year_month", "month_start", "sales"]].rename(
        columns={"sales": "actual_sales"}
    ).copy()
    for name, y_pred in predictions.items():
        mae = float(mean_absolute_error(y_test, y_pred))
        rmse = float(root_mean_squared_error(y_test, y_pred))
        metric_rows.append(
            {
                "model": name,
                "train_months": int(len(train_df)),
                "test_months": int(len(test_df)),
                "mae_usd": round(mae, 2),
                "rmse_usd": round(rmse, 2),
                "mean_actual_test_usd": round(float(np.mean(y_test)), 2),
                "mae_pct_of_mean": round((mae / float(np.mean(y_test))) * 100.0, 2)
                if np.mean(y_test) > 0
                else np.nan,
            }
        )
        safe_col = (
            "pred_"
            + name.lower()
            .replace("(", "")
            .replace(")", "")
            .replace("+", "and")
            .replace("-", "_")
            .replace("  ", " ")
            .replace(" ", "_")
        )
        pred_frame[safe_col] = np.round(y_pred, 2)

    comparison_df = (
        pd.DataFrame(metric_rows)
        .sort_values("rmse_usd", ascending=True)
        .reset_index(drop=True)
    )
    pred_frame["actual_sales"] = pred_frame["actual_sales"].round(2)

    meta = {
        "train_start": str(train_df["year_month"].iloc[0]),
        "train_end": str(train_df["year_month"].iloc[-1]),
        "test_start": str(test_df["year_month"].iloc[0]),
        "test_end": str(test_df["year_month"].iloc[-1]),
        "train_months": int(len(train_df)),
        "test_months": int(len(test_df)),
        "raw_total_months": int(len(monthly_df)),
        "best_model_by_rmse": str(comparison_df.loc[0, "model"]),
        "best_rmse_usd": float(comparison_df.loc[0, "rmse_usd"]),
        "best_mae_usd": float(comparison_df.loc[0, "mae_usd"]),
        "random_state": random_state,
    }
    return comparison_df, pred_frame, meta


def plot_forecast_comparison(
    monthly_df: pd.DataFrame,
    pred_df: pd.DataFrame,
    comparison_df: pd.DataFrame,
    output_path: str | Path = DEFAULT_FORECAST_CHARTS_DIR / "monthly_sales_forecast_comparison.png",
) -> Path:
    """Render actual monthly sales vs holdout forecasts and MAE/RMSE bar comparison."""
    setup_plot_style()
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.5), gridspec_kw={"width_ratios": [1.5, 1.0]})

    # Left: Full history + holdout predictions
    axes[0].plot(
        monthly_df["month_start"],
        monthly_df["sales"],
        color=PALETTE_PRIMARY,
        linewidth=2.0,
        marker="o",
        markersize=3.5,
        label="Actual Monthly Sales",
    )
    if "pred_seasonal_naive_lag_12" in pred_df.columns:
        axes[0].plot(
            pred_df["month_start"],
            pred_df["pred_seasonal_naive_lag_12"],
            color=PALETTE_ACCENT,
            linestyle="--",
            marker="s",
            markersize=4,
            label="Seasonal Naive (Lag 12)",
        )
    if "pred_ridge_regression_lag_and_calendar" in pred_df.columns:
        axes[0].plot(
            pred_df["month_start"],
            pred_df["pred_ridge_regression_lag_and_calendar"],
            color=PALETTE_SECONDARY,
            linestyle="-.",
            marker="^",
            markersize=4,
            label="Ridge Regression",
        )
    split_date = pred_df["month_start"].iloc[0]
    axes[0].axvline(split_date, color=PALETTE_LOSS, linestyle=":", linewidth=1.4, label="Chronological Split")
    axes[0].set_title("Monthly Sales: Actual vs. Chronological Holdout Forecasts")
    axes[0].set_xlabel("Month")
    axes[0].set_ylabel("Sales (USD)")
    axes[0].legend(fontsize=8)

    # Right: MAE & RMSE comparison
    comp = comparison_df.sort_values("rmse_usd", ascending=True)
    y = np.arange(len(comp))
    h = 0.36
    axes[1].barh(y + h / 2, comp["rmse_usd"], height=h, color=PALETTE_PRIMARY, label="RMSE (USD)")
    axes[1].barh(y - h / 2, comp["mae_usd"], height=h, color=PALETTE_SECONDARY, label="MAE (USD)")
    axes[1].set_yticks(y)
    axes[1].set_yticklabels(comp["model"], fontsize=8.5)
    axes[1].invert_yaxis()
    axes[1].set_title("Holdout Forecast Error Comparison (Lower = Better)")
    axes[1].set_xlabel("Error (USD)")
    axes[1].legend(fontsize=8)

    return save_figure(fig, output_path)


def format_forecasting_summary(comparison_df: pd.DataFrame, meta: dict[str, Any]) -> str:
    """Format a readable forecasting validation report."""
    lines = [
        "SALESVISION PRO - CHRONOLOGICAL SALES FORECASTING REPORT",
        "=" * 68,
        f"Total monthly periods      : {meta['raw_total_months']}",
        f"Post-lag train window      : {meta['train_start']} to {meta['train_end']} ({meta['train_months']} months)",
        f"Chronological test window  : {meta['test_start']} to {meta['test_end']} ({meta['test_months']} months)",
        f"Leakage safeguard          : Strict chronological split (train_end < test_start);",
        "                             all lag/rolling features use shift(>=1); scalers fit on train only.",
        f"Best model by RMSE         : {meta['best_model_by_rmse']}",
        f"Best RMSE / MAE            : {format_currency(meta['best_rmse_usd'])} / {format_currency(meta['best_mae_usd'])}",
        "",
        "MODEL COMPARISON (ONE-STEP-AHEAD HOLDOUT)",
        "-" * 68,
        comparison_df.to_string(index=False),
        "",
        "METHODOLOGY NOTE",
        "-" * 68,
        "- First 12 months (2014) initialize lag_12 history; models train on",
        "  2015-01..2016-12 (24 observations) and evaluate on 2017-01..2017-12.",
        "- With only 24 training months, simple seasonal baselines remain competitive",
        "  against ML models and must always be benchmarked honestly.",
        "",
    ]
    return "\n".join(lines)


def run_forecasting_pipeline(
    df: pd.DataFrame | None = None,
    data_path: str | Path = DEFAULT_CLEANED_DATA_PATH,
    reports_dir: str | Path = DEFAULT_FORECAST_REPORTS_DIR,
    charts_dir: str | Path = DEFAULT_FORECAST_CHARTS_DIR,
    test_months: int = 12,
    random_state: int = 42,
) -> dict[str, Any]:
    """Execute chronological forecasting evaluation and persist reports and chart."""
    data = load_analysis_data(data_path) if df is None else validate_analysis_df(df)
    r_dir = Path(reports_dir)
    c_dir = Path(charts_dir)
    r_dir.mkdir(parents=True, exist_ok=True)
    c_dir.mkdir(parents=True, exist_ok=True)

    monthly_df = build_monthly_sales_series(data)
    comparison_df, pred_df, meta = evaluate_forecast_models(
        monthly_df, test_months=test_months, random_state=random_state
    )

    report_paths = {
        "forecast_model_comparison": r_dir / "forecast_model_comparison.csv",
        "forecast_predictions": r_dir / "forecast_predictions.csv",
        "forecasting_summary": r_dir / "forecasting_summary.txt",
    }
    comparison_df.to_csv(report_paths["forecast_model_comparison"], index=False)
    pred_df.to_csv(report_paths["forecast_predictions"], index=False)
    report_paths["forecasting_summary"].write_text(
        format_forecasting_summary(comparison_df, meta),
        encoding="utf-8",
    )
    chart_path = plot_forecast_comparison(
        monthly_df, pred_df, comparison_df, output_path=c_dir / "monthly_sales_forecast_comparison.png"
    )
    return {
        "monthly_series": monthly_df,
        "comparison": comparison_df,
        "predictions": pred_df,
        "metadata": meta,
        "report_paths": report_paths,
        "chart_paths": {"monthly_sales_forecast_comparison": chart_path},
    }


if __name__ == "__main__":
    res = run_forecasting_pipeline()
    print(
        f"Forecasting complete: best={res['metadata']['best_model_by_rmse']} "
        f"(RMSE={res['metadata']['best_rmse_usd']:.2f}, MAE={res['metadata']['best_mae_usd']:.2f})."
    )
