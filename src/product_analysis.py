"""Phase 8: Product and category performance analysis module.

Note on source data integrity:
``Product ID`` and ``Product Name`` are NOT strictly one-to-one in Sample Superstore.
Product-level aggregations therefore group by
``(Product ID, Product Name, Category, Sub-Category)`` to preserve all distinct
records without silently merging colliding SKUs, and export an explicit ambiguity report.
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

DEFAULT_PRODUCT_CHARTS_DIR = DEFAULT_CHARTS_ROOT / "products"
DEFAULT_PRODUCT_REPORTS_DIR = DEFAULT_REPORTS_ROOT / "products"
PRODUCT_KEY_COLS: list[str] = ["Product ID", "Product Name", "Category", "Sub-Category"]


def _short_label(text: str, max_len: int = 42) -> str:
    """Truncate long product names cleanly for readable chart labels."""
    s = str(text)
    return s if len(s) <= max_len else s[: max_len - 3] + "..."


def compute_category_subcategory_performance(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compute Category and Sub-Category performance tables with weighted margins."""
    cat_df = (
        df.groupby("Category", as_index=False)
        .agg(
            orders=("Order ID", "nunique"),
            line_items=("Row ID", "count"),
            unique_product_ids=("Product ID", "nunique"),
            total_sales=("Sales", "sum"),
            total_profit=("Profit", "sum"),
            total_quantity=("Quantity", "sum"),
            avg_discount_pct=("Discount", lambda s: float(s.mean()) * 100.0),
            loss_making_rows=("Profit", lambda s: int((s < 0).sum())),
        )
        .sort_values("total_sales", ascending=False)
        .reset_index(drop=True)
    )
    pair_counts = (
        df.groupby("Category")[["Product ID", "Product Name"]]
        .apply(lambda g: int(g.drop_duplicates().shape[0]))
        .rename("unique_product_pairs")
        .reset_index()
    )
    cat_df = cat_df.merge(pair_counts, on="Category", how="left")
    ordered_cols = [
        "Category",
        "orders",
        "line_items",
        "unique_product_ids",
        "unique_product_pairs",
        "total_sales",
        "total_profit",
        "total_quantity",
        "avg_discount_pct",
        "loss_making_rows",
    ]
    cat_df = cat_df[ordered_cols]
    cat_df["profit_margin_pct"] = np.round(
        safe_profit_margin(cat_df["total_profit"], cat_df["total_sales"]), 2
    )
    cat_df["sales_share_pct"] = np.round(
        np.where(cat_df["total_sales"].sum() != 0, cat_df["total_sales"] / cat_df["total_sales"].sum() * 100.0, np.nan),
        2,
    )
    for col in ("total_sales", "total_profit", "avg_discount_pct"):
        cat_df[col] = cat_df[col].round(2)

    sub_df = (
        df.groupby(["Category", "Sub-Category"], as_index=False)
        .agg(
            orders=("Order ID", "nunique"),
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
    sub_df["profit_margin_pct"] = np.round(
        safe_profit_margin(sub_df["total_profit"], sub_df["total_sales"]), 2
    )
    for col in ("total_sales", "total_profit", "avg_discount_pct"):
        sub_df[col] = sub_df[col].round(2)

    return cat_df, sub_df


def compute_product_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate performance by ``(Product ID, Product Name, Category, Sub-Category)``."""
    prod_df = (
        df.groupby(PRODUCT_KEY_COLS, as_index=False)
        .agg(
            orders=("Order ID", "nunique"),
            line_items=("Row ID", "count"),
            total_sales=("Sales", "sum"),
            total_profit=("Profit", "sum"),
            total_quantity=("Quantity", "sum"),
            avg_discount_pct=("Discount", lambda s: float(s.mean()) * 100.0),
            max_discount_pct=("Discount", lambda s: float(s.max()) * 100.0),
            loss_making_rows=("Profit", lambda s: int((s < 0).sum())),
        )
        .sort_values("total_sales", ascending=False)
        .reset_index(drop=True)
    )
    prod_df["profit_margin_pct"] = np.round(
        safe_profit_margin(prod_df["total_profit"], prod_df["total_sales"]), 2
    )
    prod_df["avg_selling_price"] = np.round(
        np.where(prod_df["total_quantity"] > 0, prod_df["total_sales"] / prod_df["total_quantity"], np.nan),
        2,
    )
    # Keep 4 decimal places for profit so tiny negative balances are never rounded to 0.00
    prod_df["total_sales"] = prod_df["total_sales"].round(4)
    prod_df["total_profit"] = prod_df["total_profit"].round(4)
    prod_df["avg_discount_pct"] = prod_df["avg_discount_pct"].round(2)
    prod_df["max_discount_pct"] = prod_df["max_discount_pct"].round(2)
    return prod_df


def compute_product_id_name_ambiguities(df: pd.DataFrame) -> pd.DataFrame:
    """Document every non-1:1 ``Product ID`` <-> ``Product Name`` relationship."""
    records = []

    pid_groups = df.groupby("Product ID")["Product Name"].unique()
    for pid, names in pid_groups.items():
        if len(names) > 1:
            records.append(
                {
                    "ambiguity_type": "Product ID -> multiple Product Names",
                    "key_value": pid,
                    "distinct_count": int(len(names)),
                    "mapped_values": " | ".join(sorted(map(str, names))),
                }
            )

    name_groups = df.groupby("Product Name")["Product ID"].unique()
    for name, pids in name_groups.items():
        if len(pids) > 1:
            records.append(
                {
                    "ambiguity_type": "Product Name -> multiple Product IDs",
                    "key_value": name,
                    "distinct_count": int(len(pids)),
                    "mapped_values": " | ".join(sorted(map(str, pids))),
                }
            )

    columns = ["ambiguity_type", "key_value", "distinct_count", "mapped_values"]
    if not records:
        return pd.DataFrame(columns=columns)
    return (
        pd.DataFrame(records, columns=columns)
        .sort_values(["ambiguity_type", "distinct_count", "key_value"], ascending=[True, False, True])
        .reset_index(drop=True)
    )


def compute_product_rankings(
    prod_df: pd.DataFrame,
    n: int = 10,
    low_margin_threshold_pct: float = 5.0,
) -> dict[str, pd.DataFrame]:
    """Extract top/bottom products, high-sales low-profit items, and loss-makers."""
    top_sales = prod_df.nlargest(n, "total_sales").reset_index(drop=True)
    bottom_sales = prod_df.nsmallest(n, "total_sales").reset_index(drop=True)
    top_profit = prod_df.nlargest(n, "total_profit").reset_index(drop=True)
    bottom_profit = prod_df.nsmallest(n, "total_profit").reset_index(drop=True)

    sales_q75 = float(prod_df["total_sales"].quantile(0.75))
    high_sales_low_profit = (
        prod_df[
            (prod_df["total_sales"] >= sales_q75)
            & (
                (prod_df["profit_margin_pct"] < low_margin_threshold_pct)
                | (prod_df["total_profit"] <= 0)
            )
        ]
        .sort_values("total_profit", ascending=True)
        .reset_index(drop=True)
    )
    loss_making = (
        prod_df[prod_df["total_profit"] < 0]
        .sort_values("total_profit", ascending=True)
        .reset_index(drop=True)
    )

    return {
        "top_10_sales": top_sales,
        "bottom_10_sales": bottom_sales,
        "top_10_profit": top_profit,
        "bottom_10_profit": bottom_profit,
        "high_sales_low_profit": high_sales_low_profit,
        "loss_making": loss_making,
    }


def compute_product_discount_quantity_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize discount and quantity relationships within each Sub-Category."""
    records = []
    for (cat, sub), grp in df.groupby(["Category", "Sub-Category"]):
        disc_profit_corr = (
            float(grp["Discount"].corr(grp["Profit"]))
            if grp["Discount"].nunique() > 1 and grp["Profit"].nunique() > 1
            else np.nan
        )
        qty_sales_corr = (
            float(grp["Quantity"].corr(grp["Sales"]))
            if grp["Quantity"].nunique() > 1 and grp["Sales"].nunique() > 1
            else np.nan
        )
        total_sales = float(grp["Sales"].sum())
        total_profit = float(grp["Profit"].sum())
        records.append(
            {
                "Category": cat,
                "Sub-Category": sub,
                "line_items": int(len(grp)),
                "total_quantity": int(grp["Quantity"].sum()),
                "avg_quantity": round(float(grp["Quantity"].mean()), 2),
                "avg_discount_pct": round(float(grp["Discount"].mean()) * 100.0, 2),
                "profit_margin_pct": round(float(safe_profit_margin(total_profit, total_sales)), 2),
                "discount_profit_corr": round(disc_profit_corr, 4) if not np.isnan(disc_profit_corr) else np.nan,
                "quantity_sales_corr": round(qty_sales_corr, 4) if not np.isnan(qty_sales_corr) else np.nan,
            }
        )
    return (
        pd.DataFrame(records)
        .sort_values("profit_margin_pct", ascending=True)
        .reset_index(drop=True)
    )


def generate_product_charts(
    cat_df: pd.DataFrame,
    sub_df: pd.DataFrame,
    prod_df: pd.DataFrame,
    rankings: dict[str, pd.DataFrame],
    disc_qty_df: pd.DataFrame,
    charts_dir: str | Path = DEFAULT_PRODUCT_CHARTS_DIR,
) -> dict[str, Path]:
    """Generate Phase 8 product performance charts."""
    setup_plot_style()
    out_dir = Path(charts_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: dict[str, Path] = {}

    # 1. Category & Sub-Category Profit Margin
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    axes[0].bar(cat_df["Category"], cat_df["profit_margin_pct"], color=PALETTE_PRIMARY)
    axes[0].axhline(0, color="black", linewidth=0.8)
    axes[0].set_title("Profit Margin (%) by Category")
    axes[0].set_ylabel("Profit Margin (%)")

    sub_sorted = sub_df.sort_values("profit_margin_pct")
    s_colors = [PALETTE_LOSS if v < 0 else PALETTE_SECONDARY for v in sub_sorted["profit_margin_pct"]]
    axes[1].barh(sub_sorted["Sub-Category"], sub_sorted["profit_margin_pct"], color=s_colors)
    axes[1].axvline(0, color="black", linewidth=0.8)
    axes[1].set_title("Profit Margin (%) by Sub-Category")
    axes[1].set_xlabel("Profit Margin (%)")
    saved["category_subcategory_margin"] = save_figure(fig, out_dir / "category_subcategory_margin.png")

    # 2. Top 10 Products by Sales
    top_s = rankings["top_10_sales"].copy().sort_values("total_sales")
    top_s["label"] = top_s["Product Name"].map(_short_label) + " (" + top_s["Product ID"].str[-4:] + ")"
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.barh(top_s["label"], top_s["total_sales"], color=PALETTE_PRIMARY)
    ax.set_title("Top 10 Products by Sales (Grouped by Product ID + Name)")
    ax.set_xlabel("Total Sales (USD)")
    saved["top_10_products_sales"] = save_figure(fig, out_dir / "top_10_products_sales.png")

    # 3. Top 10 & Bottom 10 Products by Profit
    fig, axes = plt.subplots(1, 2, figsize=(15, 6.5))
    top_p = rankings["top_10_profit"].copy().sort_values("total_profit")
    top_p["label"] = top_p["Product Name"].map(lambda x: _short_label(x, 34))
    axes[0].barh(top_p["label"], top_p["total_profit"], color=PALETTE_SECONDARY)
    axes[0].set_title("Top 10 Most Profitable Products")
    axes[0].set_xlabel("Total Profit (USD)")

    bot_p = rankings["bottom_10_profit"].copy().sort_values("total_profit", ascending=False)
    bot_p["label"] = bot_p["Product Name"].map(lambda x: _short_label(x, 34))
    axes[1].barh(bot_p["label"], bot_p["total_profit"], color=PALETTE_LOSS)
    axes[1].axvline(0, color="black", linewidth=0.8)
    axes[1].set_title("Bottom 10 Products by Profit")
    axes[1].set_xlabel("Total Profit (USD)")
    saved["top_bottom_10_products_profit"] = save_figure(fig, out_dir / "top_bottom_10_products_profit.png")

    # 4. High-Sales vs Low-Profit Scatter
    fig, ax = plt.subplots(figsize=(10, 6))
    sales_q75 = float(prod_df["total_sales"].quantile(0.75))
    is_risk = (prod_df["total_sales"] >= sales_q75) & (
        (prod_df["profit_margin_pct"] < 5.0) | (prod_df["total_profit"] <= 0)
    )
    ax.scatter(
        prod_df.loc[~is_risk, "total_sales"],
        prod_df.loc[~is_risk, "total_profit"],
        alpha=0.45,
        color=PALETTE_PRIMARY,
        label="Other Products",
    )
    ax.scatter(
        prod_df.loc[is_risk, "total_sales"],
        prod_df.loc[is_risk, "total_profit"],
        alpha=0.8,
        color=PALETTE_LOSS,
        label="High Sales / Low Profit (<5% margin or loss)",
    )
    ax.axhline(0, color="black", linestyle="--", linewidth=0.9)
    ax.axvline(sales_q75, color=PALETTE_ACCENT, linestyle=":", linewidth=1.1, label=f"75th pct Sales (${sales_q75:,.0f})")
    ax.set_title("Product Portfolio: High-Sales vs. Low-Profit Identification")
    ax.set_xlabel("Total Sales (USD)")
    ax.set_ylabel("Total Profit (USD)")
    ax.legend()
    saved["high_sales_low_profit_scatter"] = save_figure(fig, out_dir / "high_sales_low_profit_scatter.png")

    # 5. Sub-Category Avg Discount vs Profit Margin
    fig, ax = plt.subplots(figsize=(10, 6))
    colors = [PALETTE_LOSS if v < 0 else PALETTE_SECONDARY for v in disc_qty_df["profit_margin_pct"]]
    ax.scatter(
        disc_qty_df["avg_discount_pct"],
        disc_qty_df["profit_margin_pct"],
        s=np.clip(disc_qty_df["total_quantity"] * 0.15, 40, 420),
        c=colors,
        alpha=0.78,
        edgecolors="black",
        linewidth=0.6,
    )
    for _, row in disc_qty_df.iterrows():
        ax.annotate(
            row["Sub-Category"],
            (row["avg_discount_pct"], row["profit_margin_pct"]),
            xytext=(5, 3),
            textcoords="offset points",
            fontsize=8,
        )
    ax.axhline(0, color="black", linestyle="--", linewidth=0.9)
    ax.set_title("Sub-Category Average Discount (%) vs. Profit Margin (%)")
    ax.set_xlabel("Average Discount (%)")
    ax.set_ylabel("Profit Margin (%)")
    saved["subcategory_discount_vs_margin"] = save_figure(fig, out_dir / "subcategory_discount_vs_margin.png")

    return saved


def format_product_summary(
    cat_df: pd.DataFrame,
    sub_df: pd.DataFrame,
    prod_df: pd.DataFrame,
    rankings: dict[str, pd.DataFrame],
    ambiguities_df: pd.DataFrame,
) -> str:
    """Format a concise Phase 8 product analysis report."""
    n_pid_multi = int((ambiguities_df["ambiguity_type"] == "Product ID -> multiple Product Names").sum()) if not ambiguities_df.empty else 0
    n_name_multi = int((ambiguities_df["ambiguity_type"] == "Product Name -> multiple Product IDs").sum()) if not ambiguities_df.empty else 0
    top_s = rankings["top_10_sales"].iloc[0]
    worst_p = rankings["bottom_10_profit"].iloc[0]

    lines = [
        "SALESVISION PRO - PHASE 8 PRODUCT ANALYSIS SUMMARY",
        "=" * 65,
        f"Distinct (Product ID, Product Name) pairs: {len(prod_df):,}",
        f"Ambiguous Product IDs (>1 Name)          : {n_pid_multi}",
        f"Ambiguous Product Names (>1 ID)          : {n_name_multi}",
        "Grouping Policy: (Product ID, Product Name, Category, Sub-Category)",
        "                 Preserves source records without forced SKU merging.",
        "",
        "CATEGORY PERFORMANCE",
        "-" * 65,
        cat_df[["Category", "total_sales", "total_profit", "profit_margin_pct", "sales_share_pct", "avg_discount_pct"]].to_string(index=False),
        "",
        "SUB-CATEGORY PERFORMANCE (TOP 5 & BOTTOM 5 BY PROFIT)",
        "-" * 65,
        sub_df.sort_values("total_profit", ascending=False)[["Sub-Category", "total_sales", "total_profit", "profit_margin_pct", "avg_discount_pct"]].head(5).to_string(index=False),
        "...",
        sub_df.sort_values("total_profit", ascending=True)[["Sub-Category", "total_sales", "total_profit", "profit_margin_pct", "avg_discount_pct"]].head(5).to_string(index=False),
        "",
        "KEY PRODUCT HIGHLIGHTS",
        "-" * 65,
        f"Top product by sales     : {top_s['Product Name']} [{top_s['Product ID']}] ({format_currency(top_s['total_sales'])})",
        f"Worst product by profit  : {worst_p['Product Name']} [{worst_p['Product ID']}] ({format_currency(worst_p['total_profit'])})",
        f"Loss-making products     : {len(rankings['loss_making']):,} ({len(rankings['loss_making'])/len(prod_df)*100:.2f}%)",
        f"High-sales / low-profit  : {len(rankings['high_sales_low_profit']):,} (Sales >= 75th pct & Margin < 5% or Profit <= 0)",
        "",
    ]
    return "\n".join(lines)


def run_product_analysis_pipeline(
    df: pd.DataFrame | None = None,
    data_path: str | Path = DEFAULT_CLEANED_DATA_PATH,
    reports_dir: str | Path = DEFAULT_PRODUCT_REPORTS_DIR,
    charts_dir: str | Path = DEFAULT_PRODUCT_CHARTS_DIR,
) -> dict[str, Any]:
    """Execute the full Phase 8 product analysis workflow and persist outputs."""
    data = load_analysis_data(data_path) if df is None else validate_analysis_df(df)
    r_dir = Path(reports_dir)
    r_dir.mkdir(parents=True, exist_ok=True)

    cat_df, sub_df = compute_category_subcategory_performance(data)
    prod_df = compute_product_performance(data)
    ambiguities_df = compute_product_id_name_ambiguities(data)
    rankings = compute_product_rankings(prod_df)
    disc_qty_df = compute_product_discount_quantity_analysis(data)

    report_paths = {
        "product_summary": r_dir / "product_summary.txt",
        "category_performance": r_dir / "category_performance.csv",
        "subcategory_performance": r_dir / "subcategory_performance.csv",
        "product_performance_full": r_dir / "product_performance_full.csv",
        "top_10_products_sales": r_dir / "top_10_products_sales.csv",
        "bottom_10_products_sales": r_dir / "bottom_10_products_sales.csv",
        "top_10_products_profit": r_dir / "top_10_products_profit.csv",
        "bottom_10_products_profit": r_dir / "bottom_10_products_profit.csv",
        "high_sales_low_profit_products": r_dir / "high_sales_low_profit_products.csv",
        "loss_making_products": r_dir / "loss_making_products.csv",
        "product_discount_quantity_analysis": r_dir / "product_discount_quantity_analysis.csv",
        "product_id_name_ambiguities": r_dir / "product_id_name_ambiguities.csv",
    }

    report_paths["product_summary"].write_text(
        format_product_summary(cat_df, sub_df, prod_df, rankings, ambiguities_df),
        encoding="utf-8",
    )
    cat_df.to_csv(report_paths["category_performance"], index=False)
    sub_df.to_csv(report_paths["subcategory_performance"], index=False)
    prod_df.to_csv(report_paths["product_performance_full"], index=False)
    rankings["top_10_sales"].to_csv(report_paths["top_10_products_sales"], index=False)
    rankings["bottom_10_sales"].to_csv(report_paths["bottom_10_products_sales"], index=False)
    rankings["top_10_profit"].to_csv(report_paths["top_10_products_profit"], index=False)
    rankings["bottom_10_profit"].to_csv(report_paths["bottom_10_products_profit"], index=False)
    rankings["high_sales_low_profit"].to_csv(report_paths["high_sales_low_profit_products"], index=False)
    rankings["loss_making"].to_csv(report_paths["loss_making_products"], index=False)
    disc_qty_df.to_csv(report_paths["product_discount_quantity_analysis"], index=False)
    ambiguities_df.to_csv(report_paths["product_id_name_ambiguities"], index=False)

    chart_paths = generate_product_charts(
        cat_df, sub_df, prod_df, rankings, disc_qty_df, charts_dir=charts_dir
    )

    return {
        "categories": cat_df,
        "subcategories": sub_df,
        "products": prod_df,
        "rankings": rankings,
        "ambiguities": ambiguities_df,
        "discount_quantity": disc_qty_df,
        "report_paths": report_paths,
        "chart_paths": chart_paths,
    }


if __name__ == "__main__":
    results = run_product_analysis_pipeline()
    print(f"Phase 8 product analysis complete: {len(results['report_paths'])} reports, {len(results['chart_paths'])} charts.")
