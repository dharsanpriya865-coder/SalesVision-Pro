"""Phase 12: Consolidated executive visualization dashboards & PNG catalog module."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from PIL import Image

from src.analysis_utils import (
    DEFAULT_CHARTS_ROOT,
    DEFAULT_REPORTS_ROOT,
    PALETTE_ACCENT,
    PALETTE_LOSS,
    PALETTE_PRIMARY,
    PALETTE_SECONDARY,
    load_analysis_data,
    save_figure,
    setup_plot_style,
    validate_analysis_df,
)
from src.city_analysis import compute_city_performance, compute_state_region_comparison
from src.customer_analysis import compute_customer_metrics, compute_rfm_segmentation
from src.data_cleaning import DEFAULT_CLEANED_DATA_PATH
from src.product_analysis import (
    compute_category_subcategory_performance,
    compute_product_performance,
)
from src.sales_analysis import _aggregate_sales_group, compute_time_sales_tables

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DASHBOARDS_DIR = DEFAULT_CHARTS_ROOT / "dashboards"
DEFAULT_CATALOG_CSV = DEFAULT_REPORTS_ROOT / "visualization_catalog.csv"
DEFAULT_VIZ_SUMMARY_TXT = DEFAULT_REPORTS_ROOT / "visualization_summary.txt"


def _short_label(text: str, max_len: int = 34) -> str:
    s = str(text)
    return s if len(s) <= max_len else s[: max_len - 3] + "..."


def generate_dashboards(
    df: pd.DataFrame,
    dashboards_dir: str | Path = DEFAULT_DASHBOARDS_DIR,
) -> dict[str, Path]:
    """Generate 4 consolidated 2x2 executive dashboards using Matplotlib & Seaborn."""
    setup_plot_style()
    out_dir = Path(dashboards_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: dict[str, Path] = {}

    yearly, _, monthly = compute_time_sales_tables(df)
    reg_df = _aggregate_sales_group(df, ["Region"]).sort_values("total_sales", ascending=False)
    cat_df, sub_df = compute_category_subcategory_performance(df)
    prod_df = compute_product_performance(df)
    cust_df = compute_customer_metrics(df)
    rfm_df, rfm_summary, _ = compute_rfm_segmentation(df)
    city_df = compute_city_performance(df)
    state_df = compute_state_region_comparison(df)

    # Dashboard 1: Executive Overview
    fig, axes = plt.subplots(2, 2, figsize=(14, 9.5))
    x_yr = np.arange(len(yearly))
    w = 0.36
    axes[0, 0].bar(x_yr - w / 2, yearly["total_sales"], width=w, color=PALETTE_PRIMARY, label="Sales")
    axes[0, 0].bar(x_yr + w / 2, yearly["total_profit"], width=w, color=PALETTE_SECONDARY, label="Profit")
    axes[0, 0].set_xticks(x_yr)
    axes[0, 0].set_xticklabels(yearly["Order Year"].astype(str))
    axes[0, 0].set_title("Yearly Sales & Profit")
    axes[0, 0].set_ylabel("USD")
    axes[0, 0].legend()

    axes[0, 1].plot(monthly["Year-Month"], monthly["total_sales"], color=PALETTE_PRIMARY, marker="o", markersize=3)
    step = max(1, len(monthly) // 10)
    axes[0, 1].set_xticks(range(0, len(monthly), step))
    axes[0, 1].set_xticklabels(monthly["Year-Month"].iloc[::step], rotation=40, ha="right")
    axes[0, 1].set_title("Monthly Sales Revenue Trend")
    axes[0, 1].set_ylabel("Sales (USD)")

    c_colors = [PALETTE_LOSS if v < 5 else PALETTE_SECONDARY for v in cat_df["profit_margin_pct"]]
    axes[1, 0].bar(cat_df["Category"], cat_df["profit_margin_pct"], color=c_colors)
    axes[1, 0].set_title("Category Profit Margin (%)")
    axes[1, 0].set_ylabel("Margin (%)")

    x_r = np.arange(len(reg_df))
    axes[1, 1].bar(x_r - w / 2, reg_df["total_sales"], width=w, color=PALETTE_PRIMARY, label="Sales")
    axes[1, 1].bar(x_r + w / 2, reg_df["total_profit"], width=w, color=PALETTE_SECONDARY, label="Profit")
    axes[1, 1].set_xticks(x_r)
    axes[1, 1].set_xticklabels(reg_df["Region"])
    axes[1, 1].set_title("Regional Sales & Profit")
    axes[1, 1].set_ylabel("USD")
    axes[1, 1].legend()

    fig.suptitle("SalesVision Pro – Executive Sales Overview Dashboard", fontsize=15, fontweight="bold")
    saved["dashboard_executive_overview"] = save_figure(fig, out_dir / "dashboard_executive_overview.png")

    # Dashboard 2: Product & Profitability
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    top_s = prod_df.nlargest(10, "total_sales").sort_values("total_sales")
    axes[0, 0].barh(top_s["Product Name"].map(_short_label), top_s["total_sales"], color=PALETTE_PRIMARY)
    axes[0, 0].set_title("Top 10 Products by Sales")
    axes[0, 0].set_xlabel("Sales (USD)")

    sub_sorted = sub_df.sort_values("total_profit")
    sub_colors = [PALETTE_LOSS if v < 0 else PALETTE_SECONDARY for v in sub_sorted["total_profit"]]
    axes[0, 1].barh(sub_sorted["Sub-Category"], sub_sorted["total_profit"], color=sub_colors)
    axes[0, 1].axvline(0, color="black", linewidth=0.8)
    axes[0, 1].set_title("Sub-Category Profit (USD)")
    axes[0, 1].set_xlabel("Profit (USD)")

    sc_colors = [PALETTE_LOSS if v < 0 else PALETTE_SECONDARY for v in sub_df["profit_margin_pct"]]
    axes[1, 0].scatter(sub_df["avg_discount_pct"], sub_df["profit_margin_pct"], c=sc_colors, s=85, edgecolors="black", linewidth=0.5)
    axes[1, 0].axhline(0, color="black", linestyle="--", linewidth=0.9)
    axes[1, 0].set_title("Sub-Category Avg Discount vs. Margin")
    axes[1, 0].set_xlabel("Avg Discount (%)")
    axes[1, 0].set_ylabel("Profit Margin (%)")

    q75 = float(prod_df["total_sales"].quantile(0.75))
    risk = (prod_df["total_sales"] >= q75) & ((prod_df["profit_margin_pct"] < 5.0) | (prod_df["total_profit"] <= 0))
    axes[1, 1].scatter(prod_df.loc[~risk, "total_sales"], prod_df.loc[~risk, "total_profit"], alpha=0.4, color=PALETTE_PRIMARY, label="Other")
    axes[1, 1].scatter(prod_df.loc[risk, "total_sales"], prod_df.loc[risk, "total_profit"], alpha=0.8, color=PALETTE_LOSS, label="High Sales / Low Profit")
    axes[1, 1].axhline(0, color="black", linestyle="--", linewidth=0.8)
    axes[1, 1].set_title("SKU Portfolio: Sales vs. Profit")
    axes[1, 1].set_xlabel("Total Sales (USD)")
    axes[1, 1].set_ylabel("Total Profit (USD)")
    axes[1, 1].legend(fontsize=8)

    fig.suptitle("SalesVision Pro – Product & Profitability Dashboard", fontsize=15, fontweight="bold")
    saved["dashboard_product_profitability"] = save_figure(fig, out_dir / "dashboard_product_profitability.png")

    # Dashboard 3: Customer RFM
    fig, axes = plt.subplots(2, 2, figsize=(14, 9.5))
    freq = cust_df["orders"].value_counts().sort_index()
    axes[0, 0].bar(freq.index.astype(str), freq.values, color=PALETTE_ACCENT)
    axes[0, 0].set_title("Customer Order Frequency Distribution")
    axes[0, 0].set_xlabel("Distinct Orders")
    axes[0, 0].set_ylabel("Customers")

    rfm_s = rfm_summary.sort_values("sales_share_pct")
    bar_c = [PALETTE_LOSS if str(s).startswith("At Risk") else PALETTE_PRIMARY for s in rfm_s["rfm_segment"]]
    axes[0, 1].barh(rfm_s["rfm_segment"], rfm_s["sales_share_pct"], color=bar_c)
    axes[0, 1].set_title("RFM Segment Revenue Share (%) [Red=At Risk]")
    axes[0, 1].set_xlabel("Sales Share (%)")

    pivot = rfm_df.pivot_table(index="r_score", columns="f_score", values="monetary", aggfunc="mean").sort_index(ascending=False)
    sns.heatmap(pivot, annot=True, fmt=",.0f", cmap="YlGnBu", ax=axes[1, 0])
    axes[1, 0].set_title("Avg Monetary Value by R & F Score")
    axes[1, 0].set_xlabel("Frequency Score")
    axes[1, 0].set_ylabel("Recency Score")

    sorted_sales = cust_df["total_sales"].sort_values(ascending=False).to_numpy()
    cum_pct = np.cumsum(sorted_sales) / sorted_sales.sum() * 100.0 if sorted_sales.sum() > 0 else np.zeros_like(sorted_sales)
    cust_pct = np.arange(1, len(sorted_sales) + 1) / len(sorted_sales) * 100.0
    axes[1, 1].plot(cust_pct, cum_pct, color=PALETTE_PRIMARY, linewidth=2.0, label="Cumulative Sales %")
    axes[1, 1].plot([0, 100], [0, 100], linestyle="--", color=PALETTE_LOSS, label="Equal Line")
    axes[1, 1].set_title("Customer Revenue Concentration")
    axes[1, 1].set_xlabel("Share of Customers (%)")
    axes[1, 1].set_ylabel("Cumulative Sales (%)")
    axes[1, 1].legend(fontsize=8)

    fig.suptitle("SalesVision Pro – Customer & RFM Dashboard", fontsize=15, fontweight="bold")
    saved["dashboard_customer_rfm"] = save_figure(fig, out_dir / "dashboard_customer_rfm.png")

    # Dashboard 4: Geographic Performance (no fabricated maps/coordinates)
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    top_c = city_df.nlargest(10, "total_sales").sort_values("total_sales")
    axes[0, 0].barh(top_c["city_state"], top_c["total_sales"], color=PALETTE_PRIMARY)
    axes[0, 0].set_title("Top 10 Cities (City, State) by Sales")
    axes[0, 0].set_xlabel("Sales (USD)")

    bot_c = city_df.nsmallest(10, "total_profit").sort_values("total_profit", ascending=False)
    bc_col = [PALETTE_LOSS if v < 0 else PALETTE_SECONDARY for v in bot_c["total_profit"]]
    axes[0, 1].barh(bot_c["city_state"], bot_c["total_profit"], color=bc_col)
    axes[0, 1].axvline(0, color="black", linewidth=0.8)
    axes[0, 1].set_title("Bottom 10 Cities by Profit")
    axes[0, 1].set_xlabel("Profit (USD)")

    top_st = state_df.nlargest(10, "total_sales").sort_values("total_sales")
    axes[1, 0].barh(top_st["State"], top_st["total_sales"], color=PALETTE_ACCENT)
    axes[1, 0].set_title("Top 10 States by Sales")
    axes[1, 0].set_xlabel("Sales (USD)")

    reg_m = reg_df.sort_values("profit_margin_pct")
    axes[1, 1].barh(reg_m["Region"], reg_m["profit_margin_pct"], color=PALETTE_SECONDARY)
    axes[1, 1].set_title("Regional Profit Margin (%)")
    axes[1, 1].set_xlabel("Margin (%)")

    fig.suptitle("SalesVision Pro – Geographic Performance Dashboard", fontsize=15, fontweight="bold")
    saved["dashboard_geographic_performance"] = save_figure(fig, out_dir / "dashboard_geographic_performance.png")

    return saved


def validate_and_catalog_charts(
    charts_root: str | Path = DEFAULT_CHARTS_ROOT,
    base_root: str | Path = PROJECT_ROOT,
) -> pd.DataFrame:
    """Validate every PNG chart with Pillow and build a metadata catalog DataFrame."""
    root = Path(charts_root)
    rel_base = Path(base_root)
    png_files = sorted(root.rglob("*.png")) if root.exists() else []
    records = []
    for p in png_files:
        try:
            rel_path = str(p.resolve().relative_to(rel_base.resolve())).replace("\\", "/")
        except ValueError:
            rel_path = str(p.name)
        folder = p.parent.name
        size_bytes = int(p.stat().st_size)
        try:
            with Image.open(p) as im:
                im.verify()
            with Image.open(p) as im2:
                width, height = im2.size
                img_format = im2.format
                mode = im2.mode
            status = "valid" if size_bytes > 0 and width > 0 and height > 0 else "invalid_size"
        except Exception as exc:  # pragma: no cover - defensive corruption guard
            width, height, img_format, mode = 0, 0, "ERROR", "ERROR"
            status = f"invalid: {exc}"

        records.append(
            {
                "category_folder": folder,
                "chart_name": p.name,
                "relative_path": rel_path,
                "file_size_bytes": size_bytes,
                "width_px": int(width),
                "height_px": int(height),
                "format": img_format,
                "color_mode": mode,
                "pillow_status": status,
            }
        )
    return pd.DataFrame(records)


def format_visualization_summary(catalog_df: pd.DataFrame, dashboard_count: int) -> str:
    """Format a readable Phase 12 visualization verification summary."""
    total_charts = len(catalog_df)
    valid_charts = int((catalog_df["pillow_status"] == "valid").sum()) if total_charts else 0
    total_kb = float(catalog_df["file_size_bytes"].sum()) / 1024.0 if total_charts else 0.0
    by_folder = (
        catalog_df.groupby("category_folder", as_index=False)
        .agg(chart_count=("chart_name", "count"), valid_count=("pillow_status", lambda s: int((s == "valid").sum())))
        .sort_values("category_folder")
        if total_charts
        else pd.DataFrame(columns=["category_folder", "chart_count", "valid_count"])
    )
    lines = [
        "SALESVISION PRO - PHASE 12 VISUALIZATION SUMMARY",
        "=" * 65,
        f"Dashboards generated (Phase 12): {dashboard_count}",
        f"Total PNG charts cataloged     : {total_charts}",
        f"Pillow-verified valid PNGs     : {valid_charts} / {total_charts}",
        f"Total chart storage size       : {total_kb:,.2f} KiB ({total_kb/1024:.2f} MiB)",
        "",
        "CHARTS BY FOLDER",
        "-" * 65,
        by_folder.to_string(index=False) if not by_folder.empty else "None",
        "",
    ]
    return "\n".join(lines)


def run_visualization_pipeline(
    df: pd.DataFrame | None = None,
    data_path: str | Path = DEFAULT_CLEANED_DATA_PATH,
    dashboards_dir: str | Path = DEFAULT_DASHBOARDS_DIR,
    charts_root: str | Path = DEFAULT_CHARTS_ROOT,
    catalog_path: str | Path = DEFAULT_CATALOG_CSV,
    summary_path: str | Path = DEFAULT_VIZ_SUMMARY_TXT,
) -> dict[str, Any]:
    """Generate consolidated dashboards, validate all PNGs with Pillow, and export catalog."""
    data = load_analysis_data(data_path) if df is None else validate_analysis_df(df)
    dashboard_paths = generate_dashboards(data, dashboards_dir=dashboards_dir)

    catalog_df = validate_and_catalog_charts(charts_root=charts_root)
    bad = catalog_df[catalog_df["pillow_status"] != "valid"]
    if not bad.empty:
        raise ValueError(f"Invalid PNG chart(s) detected: {bad['chart_name'].tolist()}")

    cat_p = Path(catalog_path)
    sum_p = Path(summary_path)
    cat_p.parent.mkdir(parents=True, exist_ok=True)
    sum_p.parent.mkdir(parents=True, exist_ok=True)
    catalog_df.to_csv(cat_p, index=False)
    sum_p.write_text(format_visualization_summary(catalog_df, len(dashboard_paths)), encoding="utf-8")

    return {
        "dashboard_paths": dashboard_paths,
        "catalog": catalog_df,
        "report_paths": {
            "visualization_catalog": cat_p,
            "visualization_summary": sum_p,
        },
    }


if __name__ == "__main__":
    res = run_visualization_pipeline()
    print(
        f"Phase 12 visualization complete: {len(res['dashboard_paths'])} dashboards, "
        f"{len(res['catalog'])} total PNG charts cataloged and Pillow-verified."
    )
