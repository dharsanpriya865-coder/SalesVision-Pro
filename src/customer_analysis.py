"""Phase 9: Customer purchasing behavior and descriptive RFM segmentation module.

Leakage & methodological note:
RFM scores aggregate each customer's complete purchase history up to a fixed
``snapshot_date = max(Order Date) + 1 day``. They are intended strictly for
**descriptive customer analytics** and must NOT be used directly as features to
predict past/historical orders (which would introduce future-information leakage).
"""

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
    safe_profit_margin,
    save_figure,
    setup_plot_style,
    validate_analysis_df,
)
from src.data_cleaning import DEFAULT_CLEANED_DATA_PATH

DEFAULT_CUSTOMER_CHARTS_DIR = DEFAULT_CHARTS_ROOT / "customers"
DEFAULT_CUSTOMER_REPORTS_DIR = DEFAULT_REPORTS_ROOT / "customers"


def _score_quintile(series: pd.Series, ascending_score: bool = True) -> pd.Series:
    """Assign 1-5 quantile scores deterministically, handling ties and small inputs.

    When ``ascending_score`` is True, higher values receive higher scores (used for
    Frequency and Monetary). When False, lower values receive higher scores (Recency).
    """
    n = len(series)
    if n == 0:
        return pd.Series(dtype="int64")
    if n < 5 or series.nunique() == 1:
        # Graceful deterministic scaling for tiny test sets or constant columns.
        ranks = series.rank(method="first", ascending=True)
        if n == 1:
            scores = pd.Series([3], index=series.index, dtype="int64")
        else:
            scaled = np.ceil((ranks / n) * 5.0).clip(1, 5).astype("int64")
            scores = scaled if ascending_score else (6 - scaled)
        return scores

    ranked = series.rank(method="first", ascending=True)
    labels = [1, 2, 3, 4, 5] if ascending_score else [5, 4, 3, 2, 1]
    return pd.qcut(ranked, q=5, labels=labels).astype("int64")


def _assign_rfm_segment(row: pd.Series) -> str:
    """Map R, F, M integer scores (1-5) to interpretable business segments."""
    r = int(row["r_score"])
    f = int(row["f_score"])
    m = int(row["m_score"])
    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    if r >= 3 and f >= 4:
        return "Loyal Customers"
    if r >= 4 and f <= 3 and m >= 3:
        return "Potential Loyalists"
    if r >= 4 and f <= 3:
        return "Recent / Promising"
    if r <= 2 and f >= 4:
        return "At Risk (High Frequency)"
    if r <= 2 and m >= 4:
        return "At Risk (High Value)"
    if r <= 2 and f <= 2 and m <= 2:
        return "Hibernating / Low Value"
    return "Needs Attention"


def compute_customer_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate order-level and financial metrics per unique customer."""
    cust_df = (
        df.groupby(["Customer ID", "Customer Name", "Segment"], as_index=False)
        .agg(
            orders=("Order ID", "nunique"),
            line_items=("Row ID", "count"),
            first_order_date=("Order Date", "min"),
            last_order_date=("Order Date", "max"),
            total_sales=("Sales", "sum"),
            total_profit=("Profit", "sum"),
            total_quantity=("Quantity", "sum"),
            avg_discount_pct=("Discount", lambda s: float(s.mean()) * 100.0),
            loss_making_rows=("Profit", lambda s: int((s < 0).sum())),
            total_loss_amount=("Profit", lambda s: float(s[s < 0].sum())),
        )
        .sort_values("total_sales", ascending=False)
        .reset_index(drop=True)
    )
    cust_df["avg_order_value"] = np.round(
        np.where(cust_df["orders"] > 0, cust_df["total_sales"] / cust_df["orders"], np.nan), 2
    )
    cust_df["profit_margin_pct"] = np.round(
        safe_profit_margin(cust_df["total_profit"], cust_df["total_sales"]), 2
    )
    cust_df["is_repeat_customer"] = cust_df["orders"] > 1
    for col in ("total_sales", "total_profit", "avg_discount_pct", "total_loss_amount"):
        cust_df[col] = cust_df[col].round(2)
    return cust_df


def compute_rfm_segmentation(
    df: pd.DataFrame,
    snapshot_date: pd.Timestamp | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Timestamp]:
    """Compute Recency, Frequency, Monetary scores and descriptive segments.

    Parameters
    ----------
    df:
        Validated transaction DataFrame.
    snapshot_date:
        Reference date for recency calculation. Defaults to ``max(Order Date) + 1 day``.
    """
    ref_date = (
        pd.Timestamp(df["Order Date"].max()) + pd.Timedelta(days=1)
        if snapshot_date is None
        else pd.Timestamp(snapshot_date)
    )
    cust_df = compute_customer_metrics(df)

    rfm = cust_df[
        ["Customer ID", "Customer Name", "Segment", "orders", "total_sales", "total_profit", "last_order_date"]
    ].copy()
    rfm["recency_days"] = (ref_date - rfm["last_order_date"]).dt.days.astype("int64")
    rfm["frequency"] = rfm["orders"].astype("int64")
    rfm["monetary"] = rfm["total_sales"].astype("float64")

    rfm["r_score"] = _score_quintile(rfm["recency_days"], ascending_score=False)
    rfm["f_score"] = _score_quintile(rfm["frequency"], ascending_score=True)
    rfm["m_score"] = _score_quintile(rfm["monetary"], ascending_score=True)
    rfm["rfm_score_str"] = (
        rfm["r_score"].astype(str) + rfm["f_score"].astype(str) + rfm["m_score"].astype(str)
    )
    rfm["rfm_total_score"] = (rfm["r_score"] + rfm["f_score"] + rfm["m_score"]).astype("int64")
    rfm["rfm_segment"] = rfm.apply(_assign_rfm_segment, axis=1)
    rfm["value_tier"] = np.where(
        rfm["rfm_total_score"] >= 12,
        "High Value",
        np.where(rfm["rfm_total_score"] >= 8, "Mid Value", "Low Value"),
    )

    seg_summary = (
        rfm.groupby("rfm_segment", as_index=False)
        .agg(
            customer_count=("Customer ID", "count"),
            avg_recency_days=("recency_days", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary=("monetary", "mean"),
            total_sales=("monetary", "sum"),
            total_profit=("total_profit", "sum"),
        )
        .sort_values("total_sales", ascending=False)
        .reset_index(drop=True)
    )
    seg_summary["customer_share_pct"] = np.round(
        seg_summary["customer_count"] / len(rfm) * 100.0, 2
    )
    seg_summary["sales_share_pct"] = np.round(
        np.where(seg_summary["total_sales"].sum() != 0, seg_summary["total_sales"] / seg_summary["total_sales"].sum() * 100.0, np.nan),
        2,
    )
    for col in ("avg_recency_days", "avg_frequency", "avg_monetary", "total_sales", "total_profit"):
        seg_summary[col] = seg_summary[col].round(2)

    return rfm.sort_values(["rfm_total_score", "monetary"], ascending=[False, False]).reset_index(drop=True), seg_summary, ref_date


def compute_customer_loss_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """Return customer-level loss-making transaction summary sorted by total loss."""
    loss_df = df[df["Profit"] < 0]
    if loss_df.empty:
        return pd.DataFrame(
            columns=[
                "Customer ID",
                "Customer Name",
                "Segment",
                "loss_line_items",
                "loss_orders",
                "loss_sales",
                "total_loss_profit",
                "avg_discount_pct",
            ]
        )
    summary = (
        loss_df.groupby(["Customer ID", "Customer Name", "Segment"], as_index=False)
        .agg(
            loss_line_items=("Row ID", "count"),
            loss_orders=("Order ID", "nunique"),
            loss_sales=("Sales", "sum"),
            total_loss_profit=("Profit", "sum"),
            avg_discount_pct=("Discount", lambda s: float(s.mean()) * 100.0),
        )
        .sort_values("total_loss_profit", ascending=True)
        .reset_index(drop=True)
    )
    for col in ("loss_sales", "total_loss_profit", "avg_discount_pct"):
        summary[col] = summary[col].round(2)
    return summary


def generate_customer_charts(
    cust_df: pd.DataFrame,
    rfm_df: pd.DataFrame,
    rfm_summary: pd.DataFrame,
    charts_dir: str | Path = DEFAULT_CUSTOMER_CHARTS_DIR,
) -> dict[str, Path]:
    """Generate Phase 9 customer analysis and RFM charts."""
    setup_plot_style()
    out_dir = Path(charts_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: dict[str, Path] = {}

    # 1. Top 10 Customers by Sales and Profit
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    top_s = cust_df.nlargest(10, "total_sales").sort_values("total_sales")
    axes[0].barh(top_s["Customer Name"], top_s["total_sales"], color=PALETTE_PRIMARY)
    axes[0].set_title("Top 10 Customers by Total Sales")
    axes[0].set_xlabel("Total Sales (USD)")

    top_p = cust_df.nlargest(10, "total_profit").sort_values("total_profit")
    axes[1].barh(top_p["Customer Name"], top_p["total_profit"], color=PALETTE_SECONDARY)
    axes[1].set_title("Top 10 Customers by Total Profit")
    axes[1].set_xlabel("Total Profit (USD)")
    saved["top_10_customers_sales_profit"] = save_figure(fig, out_dir / "top_10_customers_sales_profit.png")

    # 2. Customer Order Frequency Distribution
    fig, ax = plt.subplots(figsize=(9, 5))
    freq_counts = cust_df["orders"].value_counts().sort_index()
    ax.bar(freq_counts.index.astype(str), freq_counts.values, color=PALETTE_ACCENT)
    ax.set_title("Customer Order Frequency Distribution")
    ax.set_xlabel("Distinct Orders per Customer")
    ax.set_ylabel("Number of Customers")
    saved["customer_order_frequency_dist"] = save_figure(fig, out_dir / "customer_order_frequency_dist.png")

    # 3. RFM Segment Distribution (Count & Sales Share)
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    seg_s = rfm_summary.sort_values("customer_count")
    axes[0].barh(seg_s["rfm_segment"], seg_s["customer_count"], color=PALETTE_PRIMARY)
    axes[0].set_title("Customers by RFM Segment")
    axes[0].set_xlabel("Customer Count")

    seg_rev = rfm_summary.sort_values("total_sales")
    axes[1].barh(seg_rev["rfm_segment"], seg_rev["total_sales"], color=PALETTE_SECONDARY)
    axes[1].set_title("Total Sales by RFM Segment")
    axes[1].set_xlabel("Total Sales (USD)")
    saved["rfm_segment_distribution"] = save_figure(fig, out_dir / "rfm_segment_distribution.png")

    # 4. RFM Heatmap (Average Monetary by R score x F score)
    pivot = rfm_df.pivot_table(
        index="r_score", columns="f_score", values="monetary", aggfunc="mean"
    ).sort_index(ascending=False)
    fig, ax = plt.subplots(figsize=(8, 5.5))
    sns.heatmap(pivot, annot=True, fmt=",.0f", cmap="YlGnBu", ax=ax)
    ax.set_title("RFM Heatmap: Average Customer Spend (USD) by R & F Scores")
    ax.set_xlabel("Frequency Score (1=Low, 5=High)")
    ax.set_ylabel("Recency Score (1=Oldest, 5=Most Recent)")
    saved["rfm_heatmap_frequency_recency"] = save_figure(fig, out_dir / "rfm_heatmap_frequency_recency.png")

    # 5. Customer Value Concentration (Pareto / Lorenz-style curve)
    sorted_sales = cust_df["total_sales"].sort_values(ascending=False).to_numpy()
    cum_sales_pct = np.cumsum(sorted_sales) / sorted_sales.sum() * 100.0 if sorted_sales.sum() > 0 else np.zeros_like(sorted_sales)
    cust_pct = np.arange(1, len(sorted_sales) + 1) / len(sorted_sales) * 100.0
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.plot(cust_pct, cum_sales_pct, color=PALETTE_PRIMARY, linewidth=2.2, label="Cumulative Revenue Share")
    ax.plot([0, 100], [0, 100], linestyle="--", color=PALETTE_LOSS, label="Equal Distribution Line")
    ax.axvline(20, color=PALETTE_ACCENT, linestyle=":", linewidth=1.2, label="Top 20% Customers")
    ax.set_title("Customer Revenue Concentration Curve")
    ax.set_xlabel("Share of Customers (%)")
    ax.set_ylabel("Cumulative Share of Sales (%)")
    ax.legend()
    saved["customer_value_concentration"] = save_figure(fig, out_dir / "customer_value_concentration.png")

    return saved


def format_customer_summary(
    cust_df: pd.DataFrame,
    rfm_df: pd.DataFrame,
    rfm_summary: pd.DataFrame,
    loss_summary: pd.DataFrame,
    ref_date: pd.Timestamp,
) -> str:
    """Format a readable Phase 9 customer analysis summary."""
    total_customers = len(cust_df)
    repeat_customers = int(cust_df["is_repeat_customer"].sum())
    top_20_count = max(1, int(np.ceil(total_customers * 0.20)))
    top_20_sales_share = (
        cust_df.nlargest(top_20_count, "total_sales")["total_sales"].sum()
        / cust_df["total_sales"].sum()
        * 100.0
        if cust_df["total_sales"].sum() > 0
        else 0.0
    )
    top_c = cust_df.iloc[0]
    value_tier_counts = rfm_df["value_tier"].value_counts().to_dict()

    lines = [
        "SALESVISION PRO - PHASE 9 CUSTOMER ANALYSIS & RFM SUMMARY",
        "=" * 65,
        f"Total unique customers   : {total_customers:,}",
        f"Repeat customers (>1 ord): {repeat_customers:,} ({repeat_customers/total_customers*100:.2f}%)",
        f"Avg orders per customer  : {cust_df['orders'].mean():.2f}",
        f"Avg customer lifetime rev: {format_currency(cust_df['total_sales'].mean())}",
        f"Top 20% customer rev shr : {top_20_sales_share:.2f}%",
        f"Top customer by sales    : {top_c['Customer Name']} [{top_c['Customer ID']}] ({format_currency(top_c['total_sales'])})",
        f"Customers w/ loss orders : {len(loss_summary):,}",
        f"RFM snapshot date        : {ref_date.date()} (max Order Date + 1 day)",
        f"Value tiers              : {value_tier_counts}",
        "",
        "RFM METHODOLOGY & LEAKAGE SAFEGUARD",
        "-" * 65,
        "- Scoring: 1-5 quintiles using deterministic rank(method='first')",
        "  to resolve discrete Frequency ties cleanly.",
        "- Recency inverted so more recent orders receive score 5.",
        "- Leakage safeguard: Full-period RFM is descriptive only; do NOT",
        "  use these retrospective scores as order-time ML predictors.",
        "",
        "RFM SEGMENT SUMMARY",
        "-" * 65,
        rfm_summary[["rfm_segment", "customer_count", "customer_share_pct", "total_sales", "sales_share_pct", "total_profit"]].to_string(index=False),
        "",
    ]
    return "\n".join(lines)


def run_customer_analysis_pipeline(
    df: pd.DataFrame | None = None,
    data_path: str | Path = DEFAULT_CLEANED_DATA_PATH,
    reports_dir: str | Path = DEFAULT_CUSTOMER_REPORTS_DIR,
    charts_dir: str | Path = DEFAULT_CUSTOMER_CHARTS_DIR,
) -> dict[str, Any]:
    """Execute the full Phase 9 customer analysis and RFM workflow."""
    data = load_analysis_data(data_path) if df is None else validate_analysis_df(df)
    r_dir = Path(reports_dir)
    r_dir.mkdir(parents=True, exist_ok=True)

    cust_df = compute_customer_metrics(data)
    top_10_sales = cust_df.nlargest(10, "total_sales").reset_index(drop=True)
    top_10_profit = cust_df.nlargest(10, "total_profit").reset_index(drop=True)
    rfm_df, rfm_summary, ref_date = compute_rfm_segmentation(data)
    loss_summary = compute_customer_loss_transactions(data)

    report_paths = {
        "customer_summary": r_dir / "customer_summary.txt",
        "customer_metrics_full": r_dir / "customer_metrics_full.csv",
        "top_10_customers_sales": r_dir / "top_10_customers_sales.csv",
        "top_10_customers_profit": r_dir / "top_10_customers_profit.csv",
        "rfm_segmentation": r_dir / "rfm_segmentation.csv",
        "rfm_segment_summary": r_dir / "rfm_segment_summary.csv",
        "customer_loss_making_transactions": r_dir / "customer_loss_making_transactions.csv",
    }

    report_paths["customer_summary"].write_text(
        format_customer_summary(cust_df, rfm_df, rfm_summary, loss_summary, ref_date),
        encoding="utf-8",
    )
    cust_df.to_csv(report_paths["customer_metrics_full"], index=False)
    top_10_sales.to_csv(report_paths["top_10_customers_sales"], index=False)
    top_10_profit.to_csv(report_paths["top_10_customers_profit"], index=False)
    rfm_df.to_csv(report_paths["rfm_segmentation"], index=False)
    rfm_summary.to_csv(report_paths["rfm_segment_summary"], index=False)
    loss_summary.to_csv(report_paths["customer_loss_making_transactions"], index=False)

    chart_paths = generate_customer_charts(cust_df, rfm_df, rfm_summary, charts_dir=charts_dir)

    return {
        "customers": cust_df,
        "top_10_sales": top_10_sales,
        "top_10_profit": top_10_profit,
        "rfm": rfm_df,
        "rfm_summary": rfm_summary,
        "loss_summary": loss_summary,
        "snapshot_date": ref_date,
        "report_paths": report_paths,
        "chart_paths": chart_paths,
    }


if __name__ == "__main__":
    results = run_customer_analysis_pipeline()
    print(f"Phase 9 customer analysis complete: {len(results['report_paths'])} reports, {len(results['chart_paths'])} charts.")
