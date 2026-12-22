"""Phase 7: Sales performance, time-series trends, and impact analysis module."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.analysis_utils import (
    DEFAULT_CHARTS_ROOT,
    DEFAULT_REPORTS_ROOT,
    PALETTE_ACCENT,
    PALETTE_LOSS,
    PALETTE_PRIMARY,
    PALETTE_SECONDARY,
    format_currency,
    load_analysis_data,
    prepare_time_columns,
    safe_pct_change,
    safe_profit_margin,
    save_figure,
    setup_plot_style,
    validate_analysis_df,
)
from src.data_cleaning import DEFAULT_CLEANED_DATA_PATH

DEFAULT_SALES_CHARTS_DIR = DEFAULT_CHARTS_ROOT / "sales"
DEFAULT_SALES_REPORTS_DIR = DEFAULT_REPORTS_ROOT / "sales"


def compute_sales_kpis(df: pd.DataFrame) -> pd.DataFrame:
    """Compute core revenue, profitability, volume, and order-level KPIs."""
    total_sales = float(df["Sales"].sum())
    total_profit = float(df["Profit"].sum())
    total_orders = int(df["Order ID"].nunique())
    total_line_items = int(len(df))
    total_quantity = int(df["Quantity"].sum())
    total_customers = int(df["Customer ID"].nunique())
    aov = total_sales / total_orders if total_orders > 0 else np.nan
    profit_margin = float(safe_profit_margin(total_profit, total_sales))

    rows = [
        ("total_sales_usd", round(total_sales, 2), "Sum of Sales across retained line items"),
        ("total_profit_usd", round(total_profit, 2), "Sum of Profit across retained line items"),
        ("profit_margin_pct", round(profit_margin, 4), "Revenue-weighted (Profit / Sales) * 100"),
        ("total_unique_orders", total_orders, "Distinct Order ID count"),
        ("total_line_items", total_line_items, "Total retained transaction rows"),
        ("total_units_sold", total_quantity, "Sum of Quantity"),
        ("total_unique_customers", total_customers, "Distinct Customer ID count"),
        ("average_order_value_usd", round(aov, 2), "Total Sales / unique Order IDs"),
        ("avg_units_per_order", round(total_quantity / total_orders, 2), "Units / unique Order IDs"),
        ("avg_discount_pct", round(float(df["Discount"].mean()) * 100.0, 2), "Mean line-item discount"),
    ]
    return pd.DataFrame(rows, columns=["metric", "value", "notes"])


def _aggregate_sales_group(df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    """Aggregate standard sales KPIs over one or more grouping columns."""
    grouped = df.groupby(group_cols, as_index=False).agg(
        orders=("Order ID", "nunique"),
        line_items=("Row ID", "count"),
        customers=("Customer ID", "nunique"),
        total_sales=("Sales", "sum"),
        total_profit=("Profit", "sum"),
        total_quantity=("Quantity", "sum"),
        avg_discount_pct=("Discount", lambda s: float(s.mean()) * 100.0),
    )
    grouped["profit_margin_pct"] = np.round(
        safe_profit_margin(grouped["total_profit"], grouped["total_sales"]), 2
    )
    grouped["avg_order_value"] = np.round(
        np.where(grouped["orders"] > 0, grouped["total_sales"] / grouped["orders"], np.nan), 2
    )
    grouped["total_sales"] = grouped["total_sales"].round(2)
    grouped["total_profit"] = grouped["total_profit"].round(2)
    grouped["avg_discount_pct"] = grouped["avg_discount_pct"].round(2)
    return grouped


def compute_time_sales_tables(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Compute year-wise, quarter-wise, and month-wise sales performance with growth."""
    tdf = prepare_time_columns(df)

    yearly = _aggregate_sales_group(tdf, ["Order Year"]).sort_values("Order Year").reset_index(drop=True)
    yearly["yoy_sales_growth_pct"] = safe_pct_change(yearly["total_sales"]).round(2)
    yearly["yoy_profit_growth_pct"] = safe_pct_change(yearly["total_profit"]).round(2)

    quarterly = (
        _aggregate_sales_group(tdf, ["Year-Quarter", "Order Year", "Quarter"])
        .sort_values(["Order Year", "Quarter"])
        .reset_index(drop=True)
    )
    quarterly["qoq_sales_growth_pct"] = safe_pct_change(quarterly["total_sales"]).round(2)

    monthly = (
        _aggregate_sales_group(tdf, ["Year-Month", "Order Year", "Month Number", "Order Month"])
        .sort_values(["Order Year", "Month Number"])
        .reset_index(drop=True)
    )
    monthly["mom_sales_growth_pct"] = safe_pct_change(monthly["total_sales"]).round(2)
    monthly["mom_profit_growth_pct"] = safe_pct_change(monthly["total_profit"]).round(2)
    return yearly, quarterly, monthly


def compute_discount_quantity_impact(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Analyze how discount levels and order quantities relate to sales and profit."""
    disc_df = (
        df.groupby("Discount", as_index=False)
        .agg(
            line_items=("Row ID", "count"),
            total_sales=("Sales", "sum"),
            total_profit=("Profit", "sum"),
            avg_profit=("Profit", "mean"),
            loss_rows=("Profit", lambda s: int((s < 0).sum())),
        )
        .sort_values("Discount")
        .reset_index(drop=True)
    )
    disc_df["profit_margin_pct"] = np.round(
        safe_profit_margin(disc_df["total_profit"], disc_df["total_sales"]), 2
    )
    disc_df["loss_rate_pct"] = np.round((disc_df["loss_rows"] / disc_df["line_items"]) * 100.0, 2)
    disc_df["total_sales"] = disc_df["total_sales"].round(2)
    disc_df["total_profit"] = disc_df["total_profit"].round(2)
    disc_df["avg_profit"] = disc_df["avg_profit"].round(2)

    qty_df = (
        df.groupby("Quantity", as_index=False)
        .agg(
            line_items=("Row ID", "count"),
            total_sales=("Sales", "sum"),
            total_profit=("Profit", "sum"),
            avg_sales=("Sales", "mean"),
            avg_profit=("Profit", "mean"),
            avg_discount_pct=("Discount", lambda s: float(s.mean()) * 100.0),
        )
        .sort_values("Quantity")
        .reset_index(drop=True)
    )
    qty_df["profit_margin_pct"] = np.round(
        safe_profit_margin(qty_df["total_profit"], qty_df["total_sales"]), 2
    )
    for col in ("total_sales", "total_profit", "avg_sales", "avg_profit", "avg_discount_pct"):
        qty_df[col] = qty_df[col].round(2)
    return disc_df, qty_df


def compute_best_worst_periods(
    yearly: pd.DataFrame,
    quarterly: pd.DataFrame,
    monthly: pd.DataFrame,
) -> pd.DataFrame:
    """Identify best and worst periods by sales and profit at each granularity."""
    rows = []
    for level, frame, label_col in [
        ("year", yearly, "Order Year"),
        ("quarter", quarterly, "Year-Quarter"),
        ("month", monthly, "Year-Month"),
    ]:
        for metric in ("total_sales", "total_profit"):
            best = frame.loc[frame[metric].idxmax()]
            worst = frame.loc[frame[metric].idxmin()]
            best_period = str(int(best[label_col])) if level == "year" else str(best[label_col])
            worst_period = str(int(worst[label_col])) if level == "year" else str(worst[label_col])
            rows.append(
                {
                    "granularity": level,
                    "metric": metric,
                    "rank_type": "best",
                    "period": best_period,
                    "value": round(float(best[metric]), 2),
                }
            )
            rows.append(
                {
                    "granularity": level,
                    "metric": metric,
                    "rank_type": "worst",
                    "period": worst_period,
                    "value": round(float(worst[metric]), 2),
                }
            )
    return pd.DataFrame(rows)


def generate_sales_charts(
    yearly: pd.DataFrame,
    quarterly: pd.DataFrame,
    monthly: pd.DataFrame,
    region_df: pd.DataFrame,
    state_df: pd.DataFrame,
    segment_df: pd.DataFrame,
    disc_df: pd.DataFrame,
    qty_df: pd.DataFrame,
    charts_dir: str | Path = DEFAULT_SALES_CHARTS_DIR,
) -> dict[str, Path]:
    """Generate Phase 7 sales analysis charts."""
    setup_plot_style()
    out_dir = Path(charts_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: dict[str, Path] = {}

    # 1. Yearly & Quarterly sales and profit
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    x_yr = np.arange(len(yearly))
    w = 0.36
    axes[0].bar(x_yr - w / 2, yearly["total_sales"], width=w, color=PALETTE_PRIMARY, label="Sales")
    axes[0].bar(x_yr + w / 2, yearly["total_profit"], width=w, color=PALETTE_SECONDARY, label="Profit")
    axes[0].set_xticks(x_yr)
    axes[0].set_xticklabels(yearly["Order Year"].astype(str))
    axes[0].set_title("Yearly Sales & Profit")
    axes[0].set_ylabel("USD")
    axes[0].legend()

    axes[1].plot(quarterly["Year-Quarter"], quarterly["total_sales"], marker="o", color=PALETTE_PRIMARY, label="Sales")
    axes[1].plot(quarterly["Year-Quarter"], quarterly["total_profit"], marker="s", color=PALETTE_SECONDARY, label="Profit")
    axes[1].set_title("Quarterly Sales & Profit Trend")
    axes[1].set_ylabel("USD")
    axes[1].tick_params(axis="x", rotation=45)
    axes[1].legend()
    saved["yearly_quarterly_sales_profit"] = save_figure(fig, out_dir / "yearly_quarterly_sales_profit.png")

    # 2. Monthly sales trend & MoM growth
    fig, axes = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
    axes[0].plot(monthly["Year-Month"], monthly["total_sales"], marker="o", color=PALETTE_PRIMARY)
    axes[0].fill_between(range(len(monthly)), monthly["total_sales"], alpha=0.15, color=PALETTE_PRIMARY)
    axes[0].set_title("Monthly Sales Revenue Trend")
    axes[0].set_ylabel("Sales (USD)")

    mom = monthly["mom_sales_growth_pct"].fillna(0.0)
    bar_colors = [PALETTE_SECONDARY if v >= 0 else PALETTE_LOSS for v in mom]
    axes[1].bar(monthly["Year-Month"], mom, color=bar_colors)
    axes[1].axhline(0, color="black", linewidth=0.8)
    axes[1].set_title("Month-over-Month Sales Growth (%)")
    axes[1].set_ylabel("MoM Growth (%)")
    step = max(1, len(monthly) // 12)
    axes[1].set_xticks(range(0, len(monthly), step))
    axes[1].set_xticklabels(monthly["Year-Month"].iloc[::step], rotation=45, ha="right")
    saved["monthly_sales_growth_trend"] = save_figure(fig, out_dir / "monthly_sales_growth_trend.png")

    # 3. Region & Segment sales/profit/margin
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    reg_sorted = region_df.sort_values("total_sales", ascending=False)
    reg_m = reg_sorted.melt(id_vars="Region", value_vars=["total_sales", "total_profit"], var_name="Metric", value_name="USD")
    reg_m["Metric"] = reg_m["Metric"].map({"total_sales": "Sales", "total_profit": "Profit"})
    sns.barplot(data=reg_m, x="Region", y="USD", hue="Metric", palette=[PALETTE_PRIMARY, PALETTE_SECONDARY], ax=axes[0])
    axes[0].set_title("Sales & Profit by Region")
    axes[0].set_ylabel("USD")

    seg_sorted = segment_df.sort_values("total_sales", ascending=False)
    seg_m = seg_sorted.melt(id_vars="Segment", value_vars=["total_sales", "total_profit"], var_name="Metric", value_name="USD")
    seg_m["Metric"] = seg_m["Metric"].map({"total_sales": "Sales", "total_profit": "Profit"})
    sns.barplot(data=seg_m, x="Segment", y="USD", hue="Metric", palette=[PALETTE_PRIMARY, PALETTE_SECONDARY], ax=axes[1])
    axes[1].set_title("Sales & Profit by Segment")
    axes[1].set_ylabel("USD")
    saved["sales_by_region_segment"] = save_figure(fig, out_dir / "sales_by_region_segment.png")

    # 4. Top 10 & Bottom 10 States by Sales/Profit
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    top_states = state_df.nlargest(10, "total_sales").sort_values("total_sales")
    axes[0].barh(top_states["State"], top_states["total_sales"], color=PALETTE_PRIMARY)
    axes[0].set_title("Top 10 States by Total Sales")
    axes[0].set_xlabel("Sales (USD)")

    bottom_states = state_df.nsmallest(10, "total_profit").sort_values("total_profit")
    b_colors = [PALETTE_LOSS if v < 0 else PALETTE_SECONDARY for v in bottom_states["total_profit"]]
    axes[1].barh(bottom_states["State"], bottom_states["total_profit"], color=b_colors)
    axes[1].axvline(0, color="black", linewidth=0.8)
    axes[1].set_title("Bottom 10 States by Total Profit")
    axes[1].set_xlabel("Profit (USD)")
    saved["top_bottom_states_sales"] = save_figure(fig, out_dir / "top_bottom_states_sales.png")

    # 5. Discount & Quantity impact on Profit Margin
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    d_colors = [PALETTE_LOSS if v < 0 else PALETTE_SECONDARY for v in disc_df["profit_margin_pct"]]
    axes[0].bar(disc_df["Discount"].map(lambda x: f"{x:.0%}"), disc_df["profit_margin_pct"], color=d_colors)
    axes[0].axhline(0, color="black", linewidth=0.8)
    axes[0].set_title("Profit Margin (%) by Discount Tier")
    axes[0].set_xlabel("Discount Rate")
    axes[0].set_ylabel("Profit Margin (%)")
    axes[0].tick_params(axis="x", rotation=45)

    axes[1].plot(qty_df["Quantity"], qty_df["avg_profit"], marker="o", color=PALETTE_ACCENT, label="Avg Profit/Row")
    axes[1].axhline(0, color="black", linewidth=0.8, linestyle="--")
    axes[1].set_title("Average Profit by Line-Item Quantity")
    axes[1].set_xlabel("Quantity")
    axes[1].set_ylabel("Avg Profit (USD)")
    axes[1].legend()
    saved["discount_quantity_profit_impact"] = save_figure(fig, out_dir / "discount_quantity_profit_impact.png")

    return saved


def format_sales_summary(
    kpis: pd.DataFrame,
    yearly: pd.DataFrame,
    region_df: pd.DataFrame,
    segment_df: pd.DataFrame,
    best_worst: pd.DataFrame,
    disc_df: pd.DataFrame,
) -> str:
    """Format a readable Phase 7 sales analysis summary."""
    kpi_map = dict(zip(kpis["metric"], kpis["value"]))
    lines = [
        "SALESVISION PRO - PHASE 7 SALES ANALYSIS SUMMARY",
        "=" * 65,
        f"Total Sales              : {format_currency(kpi_map['total_sales_usd'])}",
        f"Total Profit             : {format_currency(kpi_map['total_profit_usd'])}",
        f"Profit Margin            : {kpi_map['profit_margin_pct']:.2f}%",
        f"Unique Orders            : {int(kpi_map['total_unique_orders']):,}",
        f"Average Order Value (AOV): {format_currency(kpi_map['average_order_value_usd'])}",
        f"Units Sold               : {int(kpi_map['total_units_sold']):,}",
        "",
        "YEAR-WISE PERFORMANCE",
        "-" * 65,
        yearly[
            ["Order Year", "orders", "total_sales", "total_profit", "profit_margin_pct", "yoy_sales_growth_pct"]
        ].to_string(index=False),
        "",
        "REGION PERFORMANCE",
        "-" * 65,
        region_df[["Region", "orders", "total_sales", "total_profit", "profit_margin_pct"]].to_string(index=False),
        "",
        "SEGMENT PERFORMANCE",
        "-" * 65,
        segment_df[["Segment", "orders", "total_sales", "total_profit", "profit_margin_pct"]].to_string(index=False),
        "",
        "BEST & WORST PERIODS",
        "-" * 65,
        best_worst.to_string(index=False),
        "",
        "DISCOUNT IMPACT SUMMARY",
        "-" * 65,
        disc_df[["Discount", "line_items", "total_sales", "total_profit", "profit_margin_pct", "loss_rate_pct"]].to_string(index=False),
        "",
    ]
    return "\n".join(lines)


def run_sales_analysis_pipeline(
    df: pd.DataFrame | None = None,
    data_path: str | Path = DEFAULT_CLEANED_DATA_PATH,
    reports_dir: str | Path = DEFAULT_SALES_REPORTS_DIR,
    charts_dir: str | Path = DEFAULT_SALES_CHARTS_DIR,
) -> dict[str, Any]:
    """Run the full Phase 7 sales analysis workflow and save reports and charts."""
    data = load_analysis_data(data_path) if df is None else validate_analysis_df(df)
    r_dir = Path(reports_dir)
    r_dir.mkdir(parents=True, exist_ok=True)

    kpis = compute_sales_kpis(data)
    yearly, quarterly, monthly = compute_time_sales_tables(data)
    region_df = _aggregate_sales_group(data, ["Region"]).sort_values("total_sales", ascending=False).reset_index(drop=True)
    state_df = _aggregate_sales_group(data, ["State"]).sort_values("total_sales", ascending=False).reset_index(drop=True)
    segment_df = _aggregate_sales_group(data, ["Segment"]).sort_values("total_sales", ascending=False).reset_index(drop=True)
    disc_df, qty_df = compute_discount_quantity_impact(data)
    best_worst = compute_best_worst_periods(yearly, quarterly, monthly)

    report_paths = {
        "sales_summary": r_dir / "sales_summary.txt",
        "sales_kpis": r_dir / "sales_kpis.csv",
        "yearly_sales": r_dir / "yearly_sales.csv",
        "quarterly_sales": r_dir / "quarterly_sales.csv",
        "monthly_sales": r_dir / "monthly_sales.csv",
        "region_sales": r_dir / "region_sales.csv",
        "state_sales": r_dir / "state_sales.csv",
        "segment_sales": r_dir / "segment_sales.csv",
        "discount_impact": r_dir / "discount_impact.csv",
        "quantity_impact": r_dir / "quantity_impact.csv",
        "best_worst_periods": r_dir / "best_worst_periods.csv",
    }

    report_paths["sales_summary"].write_text(
        format_sales_summary(kpis, yearly, region_df, segment_df, best_worst, disc_df),
        encoding="utf-8",
    )
    kpis.to_csv(report_paths["sales_kpis"], index=False)
    yearly.to_csv(report_paths["yearly_sales"], index=False)
    quarterly.to_csv(report_paths["quarterly_sales"], index=False)
    monthly.to_csv(report_paths["monthly_sales"], index=False)
    region_df.to_csv(report_paths["region_sales"], index=False)
    state_df.to_csv(report_paths["state_sales"], index=False)
    segment_df.to_csv(report_paths["segment_sales"], index=False)
    disc_df.to_csv(report_paths["discount_impact"], index=False)
    qty_df.to_csv(report_paths["quantity_impact"], index=False)
    best_worst.to_csv(report_paths["best_worst_periods"], index=False)

    chart_paths = generate_sales_charts(
        yearly, quarterly, monthly, region_df, state_df, segment_df, disc_df, qty_df, charts_dir=charts_dir
    )

    return {
        "kpis": kpis,
        "yearly": yearly,
        "quarterly": quarterly,
        "monthly": monthly,
        "regions": region_df,
        "states": state_df,
        "segments": segment_df,
        "discount_impact": disc_df,
        "quantity_impact": qty_df,
        "best_worst": best_worst,
        "report_paths": report_paths,
        "chart_paths": chart_paths,
    }


if __name__ == "__main__":
    results = run_sales_analysis_pipeline()
    print(f"Phase 7 sales analysis complete: {len(results['report_paths'])} reports, {len(results['chart_paths'])} charts.")
