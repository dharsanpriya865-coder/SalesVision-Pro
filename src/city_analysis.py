"""Phase 10: City-wise, state-wise, and regional sales analysis module.

Geographic key integrity note:
In Sample Superstore, 57 city names appear in multiple states (e.g., Columbia,
Springfield, Columbus, Jackson). All primary city-level metrics therefore group by
``(City, State, Region)`` (604 distinct city-state pairs) so homonymous cities are
never conflated. No external or fabricated geographic coordinates are generated.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.analysis_utils import (
    DEFAULT_CHARTS_ROOT,
    DEFAULT_REPORTS_ROOT,
    PALETTE_ACCENT,
    PALETTE_LOSS,
    PALETTE_PRIMARY,
    PALETTE_SECONDARY,
    format_currency,
    load_analysis_data,
    safe_profit_margin,
    save_figure,
    setup_plot_style,
    validate_analysis_df,
)
from src.data_cleaning import DEFAULT_CLEANED_DATA_PATH

DEFAULT_CITY_CHARTS_DIR = DEFAULT_CHARTS_ROOT / "cities"
DEFAULT_CITY_REPORTS_DIR = DEFAULT_REPORTS_ROOT / "cities"


def compute_city_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Compute city-level metrics uniquely keyed by ``(City, State, Region)``."""
    city_df = (
        df.groupby(["City", "State", "Region"], as_index=False)
        .agg(
            orders=("Order ID", "nunique"),
            customers=("Customer ID", "nunique"),
            line_items=("Row ID", "count"),
            total_sales=("Sales", "sum"),
            total_profit=("Profit", "sum"),
            total_quantity=("Quantity", "sum"),
            avg_discount_pct=("Discount", lambda s: float(s.mean()) * 100.0),
            loss_making_rows=("Profit", lambda s: int((s < 0).sum())),
        )
        .sort_values("total_sales", ascending=False)
        .reset_index(drop=True)
    )
    city_df["city_state"] = city_df["City"] + ", " + city_df["State"]
    city_df["profit_margin_pct"] = np.round(
        safe_profit_margin(city_df["total_profit"], city_df["total_sales"]), 2
    )
    city_df["avg_order_value"] = np.round(
        np.where(city_df["orders"] > 0, city_df["total_sales"] / city_df["orders"], np.nan), 2
    )
    for col in ("total_sales", "total_profit", "avg_discount_pct"):
        city_df[col] = city_df[col].round(2)

    cols = [
        "city_state",
        "City",
        "State",
        "Region",
        "orders",
        "customers",
        "line_items",
        "total_sales",
        "total_profit",
        "profit_margin_pct",
        "avg_order_value",
        "total_quantity",
        "avg_discount_pct",
        "loss_making_rows",
    ]
    return city_df[cols]


def compute_homonymous_city_collisions(df: pd.DataFrame) -> pd.DataFrame:
    """Identify city names shared across multiple states to document why State is required."""
    records = []
    for city, grp in df.groupby("City"):
        states = sorted(grp["State"].unique().tolist())
        if len(states) > 1:
            records.append(
                {
                    "City": city,
                    "state_count": len(states),
                    "states": " | ".join(states),
                    "combined_sales": round(float(grp["Sales"].sum()), 2),
                    "combined_profit": round(float(grp["Profit"].sum()), 2),
                }
            )
    columns = ["City", "state_count", "states", "combined_sales", "combined_profit"]
    if not records:
        return pd.DataFrame(columns=columns)
    return (
        pd.DataFrame(records, columns=columns)
        .sort_values(["state_count", "combined_sales"], ascending=[False, False])
        .reset_index(drop=True)
    )


def compute_state_region_comparison(df: pd.DataFrame) -> pd.DataFrame:
    """Compute state-level sales, profit, city count, order, and customer comparisons."""
    state_df = (
        df.groupby(["Region", "State"], as_index=False)
        .agg(
            unique_cities=("City", "nunique"),
            orders=("Order ID", "nunique"),
            customers=("Customer ID", "nunique"),
            total_sales=("Sales", "sum"),
            total_profit=("Profit", "sum"),
            total_quantity=("Quantity", "sum"),
            avg_discount_pct=("Discount", lambda s: float(s.mean()) * 100.0),
        )
        .sort_values("total_sales", ascending=False)
        .reset_index(drop=True)
    )
    state_df["profit_margin_pct"] = np.round(
        safe_profit_margin(state_df["total_profit"], state_df["total_sales"]), 2
    )
    for col in ("total_sales", "total_profit", "avg_discount_pct"):
        state_df[col] = state_df[col].round(2)
    return state_df


def generate_city_charts(
    city_df: pd.DataFrame,
    state_df: pd.DataFrame,
    loss_cities: pd.DataFrame,
    charts_dir: str | Path = DEFAULT_CITY_CHARTS_DIR,
) -> dict[str, Path]:
    """Generate Phase 10 city, state, and regional comparison charts (no fake maps)."""
    setup_plot_style()
    out_dir = Path(charts_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: dict[str, Path] = {}

    # 1. Top 10 Cities by Sales
    top_s = city_df.nlargest(10, "total_sales").sort_values("total_sales")
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.barh(top_s["city_state"], top_s["total_sales"], color=PALETTE_PRIMARY)
    ax.set_title("Top 10 Cities (City, State) by Total Sales")
    ax.set_xlabel("Total Sales (USD)")
    saved["top_10_cities_sales"] = save_figure(fig, out_dir / "top_10_cities_sales.png")

    # 2. Top 10 & Bottom 10 Cities by Profit
    fig, axes = plt.subplots(1, 2, figsize=(15, 6))
    top_p = city_df.nlargest(10, "total_profit").sort_values("total_profit")
    axes[0].barh(top_p["city_state"], top_p["total_profit"], color=PALETTE_SECONDARY)
    axes[0].set_title("Top 10 Cities by Total Profit")
    axes[0].set_xlabel("Total Profit (USD)")

    bot_p = city_df.nsmallest(10, "total_profit").sort_values("total_profit", ascending=False)
    b_colors = [PALETTE_LOSS if v < 0 else PALETTE_SECONDARY for v in bot_p["total_profit"]]
    axes[1].barh(bot_p["city_state"], bot_p["total_profit"], color=b_colors)
    axes[1].axvline(0, color="black", linewidth=0.8)
    axes[1].set_title("Bottom 10 Cities by Total Profit")
    axes[1].set_xlabel("Total Profit (USD)")
    saved["top_bottom_10_cities_profit"] = save_figure(fig, out_dir / "top_bottom_10_cities_profit.png")

    # 3. City Sales vs Profit Margin scatter (top 100 cities by sales for clarity)
    top_100 = city_df.nlargest(min(100, len(city_df)), "total_sales")
    fig, ax = plt.subplots(figsize=(10, 6))
    c_colors = [PALETTE_LOSS if v < 0 else PALETTE_SECONDARY for v in top_100["profit_margin_pct"]]
    ax.scatter(
        top_100["total_sales"],
        top_100["profit_margin_pct"],
        s=np.clip(top_100["orders"] * 3.0, 25, 420),
        c=c_colors,
        alpha=0.72,
        edgecolors="black",
        linewidth=0.5,
    )
    ax.axhline(0, color="black", linestyle="--", linewidth=0.9)
    for _, row in top_100.head(8).iterrows():
        ax.annotate(
            row["city_state"],
            (row["total_sales"], row["profit_margin_pct"]),
            xytext=(5, 3),
            textcoords="offset points",
            fontsize=8,
        )
    ax.set_title("City Sales vs. Profit Margin (%) — Top 100 Cities by Sales")
    ax.set_xlabel("Total Sales (USD)")
    ax.set_ylabel("Profit Margin (%)")
    saved["city_sales_vs_profit_margin"] = save_figure(fig, out_dir / "city_sales_vs_profit_margin.png")

    # 4. Worst 15 Loss-Making Cities
    worst_loss = loss_cities.head(15).sort_values("total_profit", ascending=False)
    fig, ax = plt.subplots(figsize=(11, 6.5))
    if not worst_loss.empty:
        ax.barh(worst_loss["city_state"], worst_loss["total_profit"], color=PALETTE_LOSS)
        ax.axvline(0, color="black", linewidth=0.8)
    ax.set_title("Top 15 Loss-Making Cities (Total Profit < 0)")
    ax.set_xlabel("Total Profit / Loss (USD)")
    saved["loss_making_cities_top15"] = save_figure(fig, out_dir / "loss_making_cities_top15.png")

    # 5. State & Region Sales/Profit Comparison (Top 15 States + Region breakdown)
    fig, axes = plt.subplots(1, 2, figsize=(15, 6))
    top_st = state_df.nlargest(15, "total_sales").sort_values("total_sales")
    axes[0].barh(top_st["State"], top_st["total_sales"], color=PALETTE_PRIMARY)
    axes[0].set_title("Top 15 States by Total Sales")
    axes[0].set_xlabel("Total Sales (USD)")

    reg_agg = (
        state_df.groupby("Region", as_index=False)[["total_sales", "total_profit", "unique_cities"]]
        .sum()
        .sort_values("total_sales", ascending=False)
    )
    x = np.arange(len(reg_agg))
    w = 0.36
    axes[1].bar(x - w / 2, reg_agg["total_sales"], width=w, color=PALETTE_PRIMARY, label="Sales")
    axes[1].bar(x + w / 2, reg_agg["total_profit"], width=w, color=PALETTE_SECONDARY, label="Profit")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(reg_agg["Region"])
    axes[1].set_title("Regional Sales & Profit Comparison")
    axes[1].set_ylabel("USD")
    axes[1].legend()
    saved["state_region_sales_profit"] = save_figure(fig, out_dir / "state_region_sales_profit.png")

    return saved


def format_city_summary(
    city_df: pd.DataFrame,
    loss_cities: pd.DataFrame,
    collisions_df: pd.DataFrame,
    state_df: pd.DataFrame,
) -> str:
    """Format a readable Phase 10 city-wise analysis report."""
    top_s = city_df.iloc[0]
    top_p = city_df.loc[city_df["total_profit"].idxmax()]
    bot_p = city_df.loc[city_df["total_profit"].idxmin()]
    reg_agg = state_df.groupby("Region", as_index=False)[
        ["unique_cities", "orders", "total_sales", "total_profit"]
    ].sum().sort_values("total_sales", ascending=False)
    reg_agg["profit_margin_pct"] = np.round(
        safe_profit_margin(reg_agg["total_profit"], reg_agg["total_sales"]), 2
    )

    lines = [
        "SALESVISION PRO - PHASE 10 CITY-WISE ANALYSIS SUMMARY",
        "=" * 65,
        f"Unique (City, State) pairs   : {len(city_df):,}",
        f"Homonymous city names (>1 ST): {len(collisions_df):,}",
        "Grouping Policy: Keyed by (City, State, Region) to prevent merging",
        "                 shared city names across different US states.",
        "Geographic Note: No fabricated coordinates or external maps used.",
        "",
        "KEY CITY HIGHLIGHTS",
        "-" * 65,
        f"Top city by sales            : {top_s['city_state']} ({format_currency(top_s['total_sales'])})",
        f"Top city by profit           : {top_p['city_state']} ({format_currency(top_p['total_profit'])})",
        f"Worst city by profit         : {bot_p['city_state']} ({format_currency(bot_p['total_profit'])})",
        f"Loss-making cities (net < 0) : {len(loss_cities):,} of {len(city_df):,} ({len(loss_cities)/len(city_df)*100:.2f}%)",
        "",
        "REGIONAL SUMMARY",
        "-" * 65,
        reg_agg.to_string(index=False),
        "",
        "TOP 5 CITIES BY SALES",
        "-" * 65,
        city_df.head(5)[["city_state", "orders", "customers", "total_sales", "total_profit", "profit_margin_pct"]].to_string(index=False),
        "",
        "TOP 5 LOSS-MAKING CITIES",
        "-" * 65,
        loss_cities.head(5)[["city_state", "orders", "customers", "total_sales", "total_profit", "profit_margin_pct"]].to_string(index=False)
        if not loss_cities.empty
        else "None",
        "",
    ]
    return "\n".join(lines)


def run_city_analysis_pipeline(
    df: pd.DataFrame | None = None,
    data_path: str | Path = DEFAULT_CLEANED_DATA_PATH,
    reports_dir: str | Path = DEFAULT_CITY_REPORTS_DIR,
    charts_dir: str | Path = DEFAULT_CITY_CHARTS_DIR,
) -> dict[str, Any]:
    """Execute the full Phase 10 city-wise analysis workflow and save outputs."""
    data = load_analysis_data(data_path) if df is None else validate_analysis_df(df)
    r_dir = Path(reports_dir)
    r_dir.mkdir(parents=True, exist_ok=True)

    city_df = compute_city_performance(data)
    top_10_sales = city_df.nlargest(10, "total_sales").reset_index(drop=True)
    top_10_profit = city_df.nlargest(10, "total_profit").reset_index(drop=True)
    bottom_10_profit = city_df.nsmallest(10, "total_profit").reset_index(drop=True)
    loss_cities = (
        city_df[city_df["total_profit"] < 0]
        .sort_values("total_profit", ascending=True)
        .reset_index(drop=True)
    )
    state_df = compute_state_region_comparison(data)
    collisions_df = compute_homonymous_city_collisions(data)

    report_paths = {
        "city_summary": r_dir / "city_summary.txt",
        "city_performance_full": r_dir / "city_performance_full.csv",
        "top_10_cities_sales": r_dir / "top_10_cities_sales.csv",
        "top_10_cities_profit": r_dir / "top_10_cities_profit.csv",
        "bottom_10_cities_profit": r_dir / "bottom_10_cities_profit.csv",
        "loss_making_cities": r_dir / "loss_making_cities.csv",
        "state_region_comparison": r_dir / "state_region_comparison.csv",
        "homonymous_city_collisions": r_dir / "homonymous_city_collisions.csv",
    }

    report_paths["city_summary"].write_text(
        format_city_summary(city_df, loss_cities, collisions_df, state_df),
        encoding="utf-8",
    )
    city_df.to_csv(report_paths["city_performance_full"], index=False)
    top_10_sales.to_csv(report_paths["top_10_cities_sales"], index=False)
    top_10_profit.to_csv(report_paths["top_10_cities_profit"], index=False)
    bottom_10_profit.to_csv(report_paths["bottom_10_cities_profit"], index=False)
    loss_cities.to_csv(report_paths["loss_making_cities"], index=False)
    state_df.to_csv(report_paths["state_region_comparison"], index=False)
    collisions_df.to_csv(report_paths["homonymous_city_collisions"], index=False)

    chart_paths = generate_city_charts(city_df, state_df, loss_cities, charts_dir=charts_dir)

    return {
        "cities": city_df,
        "top_10_sales": top_10_sales,
        "top_10_profit": top_10_profit,
        "bottom_10_profit": bottom_10_profit,
        "loss_cities": loss_cities,
        "states": state_df,
        "collisions": collisions_df,
        "report_paths": report_paths,
        "chart_paths": chart_paths,
    }


if __name__ == "__main__":
    results = run_city_analysis_pipeline()
    print(f"Phase 10 city analysis complete: {len(results['report_paths'])} reports, {len(results['chart_paths'])} charts.")
