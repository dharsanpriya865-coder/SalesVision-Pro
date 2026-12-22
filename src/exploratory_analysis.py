"""Phase 6: Exploratory Data Analysis (EDA) module."""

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

DEFAULT_EDA_CHARTS_DIR = DEFAULT_CHARTS_ROOT / "eda"
DEFAULT_EDA_REPORTS_DIR = DEFAULT_REPORTS_ROOT
CORE_NUMERIC_COLS: tuple[str, ...] = ("Sales", "Profit", "Quantity", "Discount")


def compute_statistical_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Compute descriptive statistics including skewness and IQR for numeric fields."""
    rows = []
    for col in CORE_NUMERIC_COLS:
        s = df[col].dropna().astype("float64")
        q1 = float(s.quantile(0.25))
        q3 = float(s.quantile(0.75))
        iqr = q3 - q1
        rows.append(
            {
                "column": col,
                "count": int(s.count()),
                "mean": round(float(s.mean()), 4),
                "std": round(float(s.std()), 4),
                "min": round(float(s.min()), 4),
                "q1": round(q1, 4),
                "median": round(float(s.median()), 4),
                "q3": round(q3, 4),
                "max": round(float(s.max()), 4),
                "iqr": round(iqr, 4),
                "skewness": round(float(s.skew()), 4),
                "negative_count": int((s < 0).sum()),
                "zero_count": int((s == 0).sum()),
            }
        )
    return pd.DataFrame(rows)


def compute_correlation_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """Compute Pearson and Spearman correlation matrices in long tabular form."""
    cols = [c for c in CORE_NUMERIC_COLS if c in df.columns]
    pearson = df[cols].corr(method="pearson")
    spearman = df[cols].corr(method="spearman")

    records = []
    for c1 in cols:
        for c2 in cols:
            records.append(
                {
                    "feature_x": c1,
                    "feature_y": c2,
                    "pearson_r": round(float(pearson.loc[c1, c2]), 4),
                    "spearman_rho": round(float(spearman.loc[c1, c2]), 4),
                }
            )
    return pd.DataFrame(records)


def detect_outliers_iqr_zscore(df: pd.DataFrame) -> pd.DataFrame:
    """Detect statistical outliers for core numeric metrics via IQR and Z-score."""
    records = []
    for col in CORE_NUMERIC_COLS:
        s = df[col].dropna().astype("float64")
        q1 = float(s.quantile(0.25))
        q3 = float(s.quantile(0.75))
        iqr = q3 - q1
        lower_fence = q1 - 1.5 * iqr
        upper_fence = q3 + 1.5 * iqr
        iqr_low = int((s < lower_fence).sum())
        iqr_high = int((s > upper_fence).sum())
        iqr_total = iqr_low + iqr_high

        std = float(s.std())
        if std > 0:
            z_scores = (s - float(s.mean())) / std
            z_total = int((z_scores.abs() > 3.0).sum())
        else:
            z_total = 0

        records.append(
            {
                "column": col,
                "total_records": int(len(s)),
                "q1": round(q1, 4),
                "q3": round(q3, 4),
                "iqr": round(iqr, 4),
                "iqr_lower_fence": round(lower_fence, 4),
                "iqr_upper_fence": round(upper_fence, 4),
                "iqr_low_outliers": iqr_low,
                "iqr_high_outliers": iqr_high,
                "iqr_total_outliers": iqr_total,
                "iqr_outlier_pct": round((iqr_total / len(s)) * 100.0, 2),
                "zscore_outliers_abs_gt_3": z_total,
                "zscore_outlier_pct": round((z_total / len(s)) * 100.0, 2),
            }
        )
    return pd.DataFrame(records)


def compute_category_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate Sales, Profit, Quantity, Discount, and Margin by Category & Sub-Category."""
    cat_df = (
        df.groupby(["Category", "Sub-Category"], as_index=False)
        .agg(
            line_items=("Row ID", "count"),
            orders=("Order ID", "nunique"),
            total_sales=("Sales", "sum"),
            total_profit=("Profit", "sum"),
            total_quantity=("Quantity", "sum"),
            avg_discount=("Discount", "mean"),
            loss_making_rows=("Profit", lambda s: int((s < 0).sum())),
        )
        .sort_values(["Category", "total_sales"], ascending=[True, False])
        .reset_index(drop=True)
    )
    cat_df["profit_margin_pct"] = np.round(
        safe_profit_margin(cat_df["total_profit"], cat_df["total_sales"]), 2
    )
    cat_df["total_sales"] = cat_df["total_sales"].round(2)
    cat_df["total_profit"] = cat_df["total_profit"].round(2)
    cat_df["avg_discount"] = (cat_df["avg_discount"] * 100.0).round(2)
    cat_df.rename(columns={"avg_discount": "avg_discount_pct"}, inplace=True)
    return cat_df


def compute_segment_region_summary(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compute EDA summaries for Customer Segment and Region."""
    seg_df = (
        df.groupby("Segment", as_index=False)
        .agg(
            orders=("Order ID", "nunique"),
            customers=("Customer ID", "nunique"),
            total_sales=("Sales", "sum"),
            total_profit=("Profit", "sum"),
            total_quantity=("Quantity", "sum"),
        )
        .sort_values("total_sales", ascending=False)
        .reset_index(drop=True)
    )
    seg_df["profit_margin_pct"] = np.round(
        safe_profit_margin(seg_df["total_profit"], seg_df["total_sales"]), 2
    )

    reg_df = (
        df.groupby("Region", as_index=False)
        .agg(
            orders=("Order ID", "nunique"),
            customers=("Customer ID", "nunique"),
            total_sales=("Sales", "sum"),
            total_profit=("Profit", "sum"),
            total_quantity=("Quantity", "sum"),
        )
        .sort_values("total_sales", ascending=False)
        .reset_index(drop=True)
    )
    reg_df["profit_margin_pct"] = np.round(
        safe_profit_margin(reg_df["total_profit"], reg_df["total_sales"]), 2
    )
    return seg_df, reg_df


def compute_monthly_trend(df: pd.DataFrame) -> pd.DataFrame:
    """Compute chronological monthly Sales, Profit, Orders, Margin, and MoM growth."""
    tdf = prepare_time_columns(df)
    monthly = (
        tdf.groupby(["Year-Month", "Order Year", "Month Number", "Order Month"], as_index=False)
        .agg(
            orders=("Order ID", "nunique"),
            line_items=("Row ID", "count"),
            total_sales=("Sales", "sum"),
            total_profit=("Profit", "sum"),
            total_quantity=("Quantity", "sum"),
            avg_discount_pct=("Discount", lambda s: float(s.mean()) * 100.0),
        )
        .sort_values(["Order Year", "Month Number"])
        .reset_index(drop=True)
    )
    monthly["profit_margin_pct"] = np.round(
        safe_profit_margin(monthly["total_profit"], monthly["total_sales"]), 2
    )
    monthly["mom_sales_growth_pct"] = safe_pct_change(monthly["total_sales"]).round(2)
    monthly["total_sales"] = monthly["total_sales"].round(2)
    monthly["total_profit"] = monthly["total_profit"].round(2)
    monthly["avg_discount_pct"] = monthly["avg_discount_pct"].round(2)
    return monthly


def compute_loss_overview(df: pd.DataFrame) -> dict[str, Any]:
    """Summarize loss-making transactions and net-negative product pairs."""
    loss_rows = df[df["Profit"] < -1e-6]
    prod_profit = df.groupby(["Product ID", "Product Name", "Category"], as_index=False).agg(
        total_profit=("Profit", "sum"), total_sales=("Sales", "sum")
    )
    # Use tolerance to avoid misclassifying IEEE-754 -0.0 break-even sums as losses.
    loss_products = prod_profit[prod_profit["total_profit"] < -1e-6].sort_values("total_profit")
    worst_tx = loss_rows.nsmallest(5, "Profit")[
        ["Order ID", "Product Name", "City", "State", "Sales", "Discount", "Profit"]
    ]
    return {
        "loss_row_count": int(len(loss_rows)),
        "loss_row_pct": round((len(loss_rows) / len(df)) * 100.0, 2),
        "total_loss_amount": round(float(loss_rows["Profit"].sum()), 2),
        "loss_avg_discount_pct": round(float(loss_rows["Discount"].mean()) * 100.0, 2)
        if not loss_rows.empty
        else 0.0,
        "loss_product_pair_count": int(len(loss_products)),
        "total_product_pair_count": int(len(prod_profit)),
        "worst_loss_products": loss_products.head(5),
        "worst_transactions": worst_tx,
    }


def generate_eda_charts(
    df: pd.DataFrame,
    cat_df: pd.DataFrame,
    seg_df: pd.DataFrame,
    reg_df: pd.DataFrame,
    monthly_df: pd.DataFrame,
    charts_dir: str | Path = DEFAULT_EDA_CHARTS_DIR,
) -> dict[str, Path]:
    """Generate all Phase 6 EDA charts using Matplotlib and Seaborn."""
    setup_plot_style()
    out_dir = Path(charts_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: dict[str, Path] = {}

    # 1. Numeric distributions (Sales, Profit, Quantity, Discount)
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    plot_specs = [
        ("Sales", "Sales Distribution (Log X-scale)", PALETTE_PRIMARY, True),
        ("Profit", "Profit Distribution (Zoomed 1st–99th pct)", PALETTE_SECONDARY, False),
        ("Quantity", "Quantity Ordered Distribution", PALETTE_ACCENT, False),
        ("Discount", "Discount Rate Distribution", PALETTE_LOSS, False),
    ]
    for ax, (col, title, color, log_x) in zip(axes.flat, plot_specs):
        series = df[col].dropna()
        if col == "Profit" and len(series) > 20:
            low, high = series.quantile(0.01), series.quantile(0.99)
            series = series[(series >= low) & (series <= high)]
        if log_x:
            series = series[series > 0]
            sns.histplot(series, bins=35, log_scale=True, color=color, ax=ax, kde=False)
        elif col == "Quantity":
            sns.countplot(x=series.astype(int), color=color, ax=ax)
        else:
            sns.histplot(series, bins=30, color=color, ax=ax, kde=(col == "Profit"))
        ax.set_title(title)
        ax.set_xlabel(col)
        ax.set_ylabel("Count")
    fig.suptitle("EDA: Distributions of Core Numerical Variables", fontsize=14, fontweight="bold")
    saved["distributions_numeric"] = save_figure(fig, out_dir / "distributions_numeric.png")

    # 2. Sales vs Profit scatter
    fig, ax = plt.subplots(figsize=(10, 6))
    sns.scatterplot(
        data=df,
        x="Sales",
        y="Profit",
        hue="Category",
        size="Discount",
        sizes=(18, 160),
        alpha=0.55,
        ax=ax,
    )
    ax.axhline(0, color=PALETTE_LOSS, linestyle="--", linewidth=1.1, label="Break-even ($0)")
    ax.set_title("EDA: Sales vs. Profit by Category and Discount")
    ax.set_xlabel("Sales (USD)")
    ax.set_ylabel("Profit (USD)")
    ax.legend(bbox_to_anchor=(1.02, 1), loc="upper left", frameon=True)
    saved["sales_vs_profit_scatter"] = save_figure(fig, out_dir / "sales_vs_profit_scatter.png")

    # 3. Category & Sub-Category comparisons
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    cat_agg = (
        cat_df.groupby("Category", as_index=False)[["total_sales", "total_profit"]].sum()
    )
    cat_melt = cat_agg.melt(id_vars="Category", var_name="Metric", value_name="USD")
    cat_melt["Metric"] = cat_melt["Metric"].map(
        {"total_sales": "Total Sales", "total_profit": "Total Profit"}
    )
    sns.barplot(
        data=cat_melt,
        x="Category",
        y="USD",
        hue="Metric",
        palette=[PALETTE_PRIMARY, PALETTE_SECONDARY],
        ax=axes[0],
    )
    axes[0].set_title("Sales & Profit by Category")
    axes[0].set_ylabel("Amount (USD)")

    sub_sorted = cat_df.sort_values("total_profit", ascending=True)
    colors = [PALETTE_LOSS if v < 0 else PALETTE_SECONDARY for v in sub_sorted["total_profit"]]
    axes[1].barh(sub_sorted["Sub-Category"], sub_sorted["total_profit"], color=colors)
    axes[1].axvline(0, color="black", linewidth=0.8)
    axes[1].set_title("Profit by Sub-Category")
    axes[1].set_xlabel("Total Profit (USD)")
    saved["category_subcategory_performance"] = save_figure(
        fig, out_dir / "category_subcategory_performance.png"
    )

    # 4. Segment & Region analysis
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    seg_melt = seg_df.melt(
        id_vars="Segment", value_vars=["total_sales", "total_profit"], var_name="Metric", value_name="USD"
    )
    seg_melt["Metric"] = seg_melt["Metric"].map(
        {"total_sales": "Total Sales", "total_profit": "Total Profit"}
    )
    sns.barplot(
        data=seg_melt,
        x="Segment",
        y="USD",
        hue="Metric",
        palette=[PALETTE_PRIMARY, PALETTE_SECONDARY],
        ax=axes[0],
    )
    axes[0].set_title("Sales & Profit by Customer Segment")
    axes[0].set_ylabel("Amount (USD)")

    reg_melt = reg_df.melt(
        id_vars="Region", value_vars=["total_sales", "total_profit"], var_name="Metric", value_name="USD"
    )
    reg_melt["Metric"] = reg_melt["Metric"].map(
        {"total_sales": "Total Sales", "total_profit": "Total Profit"}
    )
    sns.barplot(
        data=reg_melt,
        x="Region",
        y="USD",
        hue="Metric",
        palette=[PALETTE_PRIMARY, PALETTE_SECONDARY],
        ax=axes[1],
    )
    axes[1].set_title("Sales & Profit by Region")
    axes[1].set_ylabel("Amount (USD)")
    saved["segment_region_performance"] = save_figure(
        fig, out_dir / "segment_region_performance.png"
    )

    # 5. Monthly, Quarterly & Yearly trends
    tdf = prepare_time_columns(df)
    qtr_df = tdf.groupby("Year-Quarter", as_index=False)["Sales"].sum().sort_values("Year-Quarter")
    yr_df = tdf.groupby("Order Year", as_index=False)[["Sales", "Profit"]].sum().sort_values("Order Year")

    fig, axes = plt.subplots(3, 1, figsize=(12, 11))
    axes[0].plot(monthly_df["Year-Month"], monthly_df["total_sales"], marker="o", color=PALETTE_PRIMARY)
    axes[0].set_title("Monthly Sales Trend")
    axes[0].set_ylabel("Sales (USD)")
    tick_step = max(1, len(monthly_df) // 12)
    axes[0].set_xticks(range(0, len(monthly_df), tick_step))
    axes[0].set_xticklabels(monthly_df["Year-Month"].iloc[::tick_step], rotation=45, ha="right")

    axes[1].bar(qtr_df["Year-Quarter"], qtr_df["Sales"], color=PALETTE_ACCENT)
    axes[1].set_title("Quarterly Sales Trend")
    axes[1].set_ylabel("Sales (USD)")
    axes[1].tick_params(axis="x", rotation=45)

    x_yr = np.arange(len(yr_df))
    w = 0.36
    axes[2].bar(x_yr - w / 2, yr_df["Sales"], width=w, label="Sales", color=PALETTE_PRIMARY)
    axes[2].bar(x_yr + w / 2, yr_df["Profit"], width=w, label="Profit", color=PALETTE_SECONDARY)
    axes[2].set_xticks(x_yr)
    axes[2].set_xticklabels(yr_df["Order Year"].astype(str))
    axes[2].set_title("Yearly Sales and Profit Comparison")
    axes[2].set_ylabel("Amount (USD)")
    axes[2].legend()
    saved["time_trends_monthly_quarterly_yearly"] = save_figure(
        fig, out_dir / "time_trends_monthly_quarterly_yearly.png"
    )

    # 6. Correlation heatmap
    corr_matrix = df[list(CORE_NUMERIC_COLS)].corr(method="pearson")
    fig, ax = plt.subplots(figsize=(7, 5.5))
    sns.heatmap(
        corr_matrix,
        annot=True,
        fmt=".3f",
        cmap="RdBu_r",
        center=0.0,
        vmin=-1.0,
        vmax=1.0,
        square=True,
        ax=ax,
    )
    ax.set_title("EDA: Pearson Correlation Heatmap (Core Numeric Variables)")
    saved["correlation_heatmap"] = save_figure(fig, out_dir / "correlation_heatmap.png")

    return saved


def format_eda_summary(
    df: pd.DataFrame,
    stats_df: pd.DataFrame,
    outlier_df: pd.DataFrame,
    corr_df: pd.DataFrame,
    cat_df: pd.DataFrame,
    seg_df: pd.DataFrame,
    reg_df: pd.DataFrame,
    monthly_df: pd.DataFrame,
    loss_info: dict[str, Any],
) -> str:
    """Format a concise, evidence-based Phase 6 EDA summary report."""
    sales_profit_r = corr_df.loc[
        (corr_df["feature_x"] == "Sales") & (corr_df["feature_y"] == "Profit"), "pearson_r"
    ].iloc[0]
    disc_profit_r = corr_df.loc[
        (corr_df["feature_x"] == "Discount") & (corr_df["feature_y"] == "Profit"), "pearson_r"
    ].iloc[0]
    best_month = monthly_df.loc[monthly_df["total_sales"].idxmax()]
    worst_month = monthly_df.loc[monthly_df["total_sales"].idxmin()]

    cat_summary = (
        cat_df.groupby("Category", as_index=False)[["total_sales", "total_profit"]].sum()
    )
    cat_summary["profit_margin_pct"] = np.round(
        safe_profit_margin(cat_summary["total_profit"], cat_summary["total_sales"]), 2
    )

    lines = [
        "SALESVISION PRO - PHASE 6 EXPLORATORY DATA ANALYSIS SUMMARY",
        "=" * 65,
        f"Dataset rows x cols      : {df.shape[0]:,} x {df.shape[1]}",
        f"Order Date range         : {df['Order Date'].min().date()} to {df['Order Date'].max().date()}",
        f"Unique orders / customers: {df['Order ID'].nunique():,} / {df['Customer ID'].nunique():,}",
        f"Total Sales              : {format_currency(df['Sales'].sum())}",
        f"Total Profit             : {format_currency(df['Profit'].sum())}",
        f"Overall Profit Margin    : {safe_profit_margin(df['Profit'].sum(), df['Sales'].sum()):.2f}%",
        "",
        "KEY CORRELATIONS (PEARSON)",
        "-" * 65,
        f"Sales vs Profit          : r = {sales_profit_r:.4f}",
        f"Discount vs Profit       : r = {disc_profit_r:.4f}",
        "",
        "NUMERICAL DESCRIPTIVE STATISTICS",
        "-" * 65,
        stats_df.to_string(index=False),
        "",
        "OUTLIER DETECTION (IQR & |Z-SCORE| > 3)",
        "-" * 65,
        outlier_df[
            ["column", "iqr_total_outliers", "iqr_outlier_pct", "zscore_outliers_abs_gt_3"]
        ].to_string(index=False),
        "",
        "CATEGORY SUMMARY",
        "-" * 65,
        cat_summary.to_string(index=False),
        "",
        "SEGMENT SUMMARY",
        "-" * 65,
        seg_df.to_string(index=False),
        "",
        "REGION SUMMARY",
        "-" * 65,
        reg_df.to_string(index=False),
        "",
        "MONTHLY EXTREMES",
        "-" * 65,
        f"Highest-sales month      : {best_month['Year-Month']} ({format_currency(best_month['total_sales'])})",
        f"Lowest-sales month       : {worst_month['Year-Month']} ({format_currency(worst_month['total_sales'])})",
        "",
        "LOSS-MAKING TRANSACTIONS & PRODUCTS",
        "-" * 65,
        f"Loss-making line items   : {loss_info['loss_row_count']:,} ({loss_info['loss_row_pct']:.2f}%)",
        f"Total loss amount        : {format_currency(loss_info['total_loss_amount'])}",
        f"Avg discount on losses   : {loss_info['loss_avg_discount_pct']:.2f}%",
        (
            f"Net-negative products    : {loss_info['loss_product_pair_count']:,} "
            f"of {loss_info['total_product_pair_count']:,} (Product ID, Product Name) pairs"
        ),
        "",
    ]
    return "\n".join(lines)


def run_eda_pipeline(
    df: pd.DataFrame | None = None,
    data_path: str | Path = DEFAULT_CLEANED_DATA_PATH,
    reports_dir: str | Path = DEFAULT_EDA_REPORTS_DIR,
    charts_dir: str | Path = DEFAULT_EDA_CHARTS_DIR,
) -> dict[str, Any]:
    """Execute the full Phase 6 EDA workflow and persist reports and charts."""
    data = load_analysis_data(data_path) if df is None else validate_analysis_df(df)
    r_dir = Path(reports_dir)
    r_dir.mkdir(parents=True, exist_ok=True)

    stats_df = compute_statistical_summary(data)
    corr_df = compute_correlation_analysis(data)
    outlier_df = detect_outliers_iqr_zscore(data)
    cat_df = compute_category_analysis(data)
    seg_df, reg_df = compute_segment_region_summary(data)
    monthly_df = compute_monthly_trend(data)
    loss_info = compute_loss_overview(data)

    report_paths = {
        "eda_summary": r_dir / "eda_summary.txt",
        "correlation_analysis": r_dir / "correlation_analysis.csv",
        "outlier_analysis": r_dir / "outlier_analysis.csv",
        "category_analysis": r_dir / "category_analysis.csv",
        "monthly_trend": r_dir / "monthly_trend.csv",
    }

    report_paths["eda_summary"].write_text(
        format_eda_summary(
            data, stats_df, outlier_df, corr_df, cat_df, seg_df, reg_df, monthly_df, loss_info
        ),
        encoding="utf-8",
    )
    corr_df.to_csv(report_paths["correlation_analysis"], index=False)
    outlier_df.to_csv(report_paths["outlier_analysis"], index=False)
    cat_df.to_csv(report_paths["category_analysis"], index=False)
    monthly_df.to_csv(report_paths["monthly_trend"], index=False)

    chart_paths = generate_eda_charts(
        data, cat_df, seg_df, reg_df, monthly_df, charts_dir=charts_dir
    )

    return {
        "stats": stats_df,
        "correlations": corr_df,
        "outliers": outlier_df,
        "categories": cat_df,
        "segments": seg_df,
        "regions": reg_df,
        "monthly_trend": monthly_df,
        "loss_info": loss_info,
        "report_paths": report_paths,
        "chart_paths": chart_paths,
    }


if __name__ == "__main__":
    results = run_eda_pipeline()
    print(f"Phase 6 EDA complete: {len(results['report_paths'])} reports, {len(results['chart_paths'])} charts.")
