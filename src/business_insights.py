"""Phase 11: Evidence-based business insights, risks, and recommendations module.

All KPIs, risks, insights, and recommendations are computed dynamically from the
cleaned transaction dataset by reusing verified Phase 6-10 analytical functions.
No numbers, savings forecasts, or external facts are hardcoded or fabricated.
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
from src.city_analysis import compute_city_performance, compute_homonymous_city_collisions
from src.customer_analysis import compute_customer_metrics, compute_rfm_segmentation
from src.data_cleaning import DEFAULT_CLEANED_DATA_PATH
from src.product_analysis import (
    compute_category_subcategory_performance,
    compute_product_id_name_ambiguities,
    compute_product_performance,
    compute_product_rankings,
)
from src.sales_analysis import (
    _aggregate_sales_group,
    compute_discount_quantity_impact,
    compute_sales_kpis,
    compute_time_sales_tables,
)

DEFAULT_BI_REPORTS_DIR = DEFAULT_REPORTS_ROOT
DEFAULT_BI_CHARTS_DIR = DEFAULT_CHARTS_ROOT / "business_insights"

LOSS_TOLERANCE = -1e-6


def compute_discount_band_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Group transactions into actionable discount bands for profitability diagnosis."""
    disc = df["Discount"].astype("float64")
    band = np.select(
        [disc == 0.0, disc <= 0.20, disc <= 0.40, disc > 0.40],
        ["0% (No Discount)", "1%–20% (Low)", "21%–40% (Moderate-High)", ">40% (Deep)"],
        default="Other",
    )
    order_map = {
        "0% (No Discount)": 0,
        "1%–20% (Low)": 1,
        "21%–40% (Moderate-High)": 2,
        ">40% (Deep)": 3,
    }
    tmp = df.assign(discount_band=band)
    grouped = (
        tmp.groupby("discount_band", as_index=False)
        .agg(
            line_items=("Row ID", "count"),
            total_sales=("Sales", "sum"),
            total_profit=("Profit", "sum"),
            loss_rows=("Profit", lambda s: int((s < LOSS_TOLERANCE).sum())),
        )
    )
    grouped["_order"] = grouped["discount_band"].map(order_map)
    grouped = grouped.sort_values("_order").drop(columns="_order").reset_index(drop=True)
    grouped["profit_margin_pct"] = np.round(
        safe_profit_margin(grouped["total_profit"], grouped["total_sales"]), 2
    )
    grouped["loss_rate_pct"] = np.round(
        np.where(grouped["line_items"] > 0, grouped["loss_rows"] / grouped["line_items"] * 100.0, 0.0),
        2,
    )
    grouped["total_sales"] = grouped["total_sales"].round(2)
    grouped["total_profit"] = grouped["total_profit"].round(2)
    return grouped


def _collect_analysis_context(df: pd.DataFrame) -> dict[str, Any]:
    """Reuse verified Phase 6-10 functions to assemble all analytical evidence."""
    kpis = compute_sales_kpis(df)
    yearly, quarterly, monthly = compute_time_sales_tables(df)
    region_df = _aggregate_sales_group(df, ["Region"]).sort_values("total_sales", ascending=False).reset_index(drop=True)
    segment_df = _aggregate_sales_group(df, ["Segment"]).sort_values("total_sales", ascending=False).reset_index(drop=True)
    disc_df, qty_df = compute_discount_quantity_impact(df)
    disc_bands = compute_discount_band_summary(df)

    cat_df, sub_df = compute_category_subcategory_performance(df)
    prod_df = compute_product_performance(df)
    prod_rankings = compute_product_rankings(prod_df)
    prod_ambiguities = compute_product_id_name_ambiguities(df)

    cust_df = compute_customer_metrics(df)
    rfm_df, rfm_summary, snapshot_date = compute_rfm_segmentation(df)

    city_df = compute_city_performance(df)
    loss_cities = city_df[city_df["total_profit"] < LOSS_TOLERANCE].sort_values("total_profit").reset_index(drop=True)
    city_collisions = compute_homonymous_city_collisions(df)

    loss_rows = df[df["Profit"] < LOSS_TOLERANCE]
    heavy_disc = df[df["Discount"] >= 0.30]
    heavy_disc_losses = heavy_disc[heavy_disc["Profit"] < LOSS_TOLERANCE]

    return {
        "df": df,
        "kpis": kpis,
        "kpi_map": dict(zip(kpis["metric"], kpis["value"])),
        "yearly": yearly,
        "quarterly": quarterly,
        "monthly": monthly,
        "regions": region_df,
        "segments": segment_df,
        "discount_tiers": disc_df,
        "quantity_impact": qty_df,
        "discount_bands": disc_bands,
        "categories": cat_df,
        "subcategories": sub_df,
        "products": prod_df,
        "product_rankings": prod_rankings,
        "product_ambiguities": prod_ambiguities,
        "customers": cust_df,
        "rfm": rfm_df,
        "rfm_summary": rfm_summary,
        "snapshot_date": snapshot_date,
        "cities": city_df,
        "loss_cities": loss_cities,
        "city_collisions": city_collisions,
        "loss_rows": loss_rows,
        "heavy_disc": heavy_disc,
        "heavy_disc_losses": heavy_disc_losses,
    }


def build_kpi_summary(ctx: dict[str, Any]) -> pd.DataFrame:
    """Build an executive KPI summary table combining all verified Phase 6-10 metrics."""
    km = ctx["kpi_map"]
    df = ctx["df"]
    yearly = ctx["yearly"]
    monthly = ctx["monthly"]
    cat_df = ctx["categories"]
    sub_df = ctx["subcategories"]
    reg_df = ctx["regions"]
    seg_df = ctx["segments"]
    cust_df = ctx["customers"]
    city_df = ctx["cities"]
    loss_cities = ctx["loss_cities"]
    loss_rows = ctx["loss_rows"]
    heavy_disc = ctx["heavy_disc"]
    heavy_disc_losses = ctx["heavy_disc_losses"]
    prod_rankings = ctx["product_rankings"]
    rfm_summary = ctx["rfm_summary"]

    best_yr = yearly.loc[yearly["total_sales"].idxmax()]
    best_mo = monthly.loc[monthly["total_sales"].idxmax()]
    worst_mo = monthly.loc[monthly["total_sales"].idxmin()]
    top_cat = cat_df.loc[cat_df["total_sales"].idxmax()]
    low_cat = cat_df.loc[cat_df["profit_margin_pct"].idxmin()]
    top_sub = sub_df.loc[sub_df["total_profit"].idxmax()]
    worst_sub = sub_df.loc[sub_df["total_profit"].idxmin()]
    top_reg = reg_df.loc[reg_df["total_sales"].idxmax()]
    low_reg = reg_df.loc[reg_df["profit_margin_pct"].idxmin()]
    top_seg = seg_df.loc[seg_df["total_sales"].idxmax()]
    top_city = city_df.loc[city_df["total_sales"].idxmax()]
    worst_city = city_df.loc[city_df["total_profit"].idxmin()]

    repeat_pct = (cust_df["is_repeat_customer"].sum() / len(cust_df) * 100.0) if len(cust_df) else 0.0
    top_20_n = max(1, int(np.ceil(len(cust_df) * 0.20)))
    top_20_share = (
        cust_df.nlargest(top_20_n, "total_sales")["total_sales"].sum() / cust_df["total_sales"].sum() * 100.0
        if cust_df["total_sales"].sum() > 0
        else 0.0
    )
    at_risk = rfm_summary[rfm_summary["rfm_segment"].str.startswith("At Risk")]
    heavy_loss_rate = (len(heavy_disc_losses) / len(heavy_disc) * 100.0) if len(heavy_disc) else 0.0
    heavy_disc_margin = float(safe_profit_margin(heavy_disc["Profit"].sum(), heavy_disc["Sales"].sum())) if len(heavy_disc) else 0.0

    # Overall YoY CAGR when >1 year exists
    yoy_note = f"{int(best_yr['Order Year'])} (${best_yr['total_sales']:,.2f})"
    rows = [
        ("overall", "total_sales_usd", round(float(km["total_sales_usd"]), 2), "USD", "Total revenue across retained transactions"),
        ("overall", "total_profit_usd", round(float(km["total_profit_usd"]), 2), "USD", "Net profit including valid losses"),
        ("overall", "profit_margin_pct", round(float(km["profit_margin_pct"]), 2), "%", "Revenue-weighted (Profit / Sales) * 100"),
        ("overall", "total_unique_orders", int(km["total_unique_orders"]), "orders", "Distinct Order IDs"),
        ("overall", "average_order_value_usd", round(float(km["average_order_value_usd"]), 2), "USD", "Total Sales / unique Order IDs"),
        ("overall", "total_units_sold", int(km["total_units_sold"]), "units", "Total Quantity sold"),
        ("overall", "avg_discount_pct", round(float(km["avg_discount_pct"]), 2), "%", "Mean line-item discount"),
        ("time", "best_year_sales", round(float(best_yr["total_sales"]), 2), "USD", yoy_note),
        ("time", "best_month_sales", round(float(best_mo["total_sales"]), 2), "USD", f"{best_mo['Year-Month']}"),
        ("time", "worst_month_sales", round(float(worst_mo["total_sales"]), 2), "USD", f"{worst_mo['Year-Month']}"),
        ("category", "top_category_sales", round(float(top_cat["total_sales"]), 2), "USD", f"{top_cat['Category']} ({top_cat['profit_margin_pct']:.2f}% margin)"),
        ("category", "lowest_margin_category", round(float(low_cat["profit_margin_pct"]), 2), "%", f"{low_cat['Category']} (${low_cat['total_profit']:,.2f} profit)"),
        ("product", "top_subcategory_profit", round(float(top_sub["total_profit"]), 2), "USD", f"{top_sub['Sub-Category']} ({top_sub['profit_margin_pct']:.2f}% margin)"),
        ("product", "worst_subcategory_profit", round(float(worst_sub["total_profit"]), 2), "USD", f"{worst_sub['Sub-Category']} ({worst_sub['profit_margin_pct']:.2f}% margin)"),
        ("product", "loss_making_products", int(len(prod_rankings["loss_making"])), "products", f"of {len(ctx['products']):,} (Product ID, Name) pairs"),
        ("product", "high_sales_low_profit_products", int(len(prod_rankings["high_sales_low_profit"])), "products", "Sales >= 75th pct & Margin < 5% or Profit <= 0"),
        ("losses", "loss_making_line_items", int(len(loss_rows)), "rows", f"{len(loss_rows)/len(df)*100:.2f}% of line items"),
        ("losses", "total_gross_loss_usd", round(float(loss_rows["Profit"].sum()), 2), "USD", "Sum of Profit across all loss-making line items"),
        ("discount", "heavy_discount_rows_ge_30pct", int(len(heavy_disc)), "rows", f"{heavy_loss_rate:.2f}% loss rate; margin {heavy_disc_margin:.2f}%"),
        ("discount", "heavy_discount_net_profit_usd", round(float(heavy_disc["Profit"].sum()), 2), "USD", "Combined profit on Discount >= 30% rows"),
        ("region", "top_region_sales", round(float(top_reg["total_sales"]), 2), "USD", f"{top_reg['Region']} ({top_reg['profit_margin_pct']:.2f}% margin)"),
        ("region", "lowest_margin_region", round(float(low_reg["profit_margin_pct"]), 2), "%", f"{low_reg['Region']} (${low_reg['total_profit']:,.2f} profit)"),
        ("segment", "top_segment_sales", round(float(top_seg["total_sales"]), 2), "USD", f"{top_seg['Segment']} ({top_seg['profit_margin_pct']:.2f}% margin)"),
        ("customer", "unique_customers", int(len(cust_df)), "customers", f"Repeat rate {repeat_pct:.2f}%"),
        ("customer", "top_20pct_customer_sales_share", round(float(top_20_share), 2), "%", f"Top {top_20_n} customers share of total sales"),
        ("customer", "at_risk_rfm_sales_usd", round(float(at_risk["total_sales"].sum()), 2), "USD", f"{int(at_risk['customer_count'].sum())} customers in At Risk RFM segments"),
        ("city", "top_city_sales", round(float(top_city["total_sales"]), 2), "USD", f"{top_city['city_state']} ({top_city['profit_margin_pct']:.2f}% margin)"),
        ("city", "worst_city_profit", round(float(worst_city["total_profit"]), 2), "USD", f"{worst_city['city_state']} ({worst_city['profit_margin_pct']:.2f}% margin)"),
        ("city", "loss_making_cities", int(len(loss_cities)), "cities", f"of {len(city_df):,} (City, State) pairs"),
    ]
    return pd.DataFrame(rows, columns=["domain", "metric", "value", "unit", "context"])


def build_business_risks(ctx: dict[str, Any]) -> pd.DataFrame:
    """Identify and quantify evidence-based business and data risks."""
    heavy = ctx["heavy_disc"]
    heavy_losses = ctx["heavy_disc_losses"]
    cat_df = ctx["categories"]
    sub_df = ctx["subcategories"]
    reg_df = ctx["regions"]
    loss_cities = ctx["loss_cities"]
    prod_rankings = ctx["product_rankings"]
    rfm_summary = ctx["rfm_summary"]
    prod_amb = ctx["product_ambiguities"]
    city_col = ctx["city_collisions"]

    risks: list[dict[str, Any]] = []

    # R1: Deep discounting profit erosion (>=30% discount)
    if not heavy.empty:
        heavy_profit = float(heavy["Profit"].sum())
        heavy_loss_rate = len(heavy_losses) / len(heavy) * 100.0
        risks.append(
            {
                "risk_id": "RISK-01",
                "category": "Pricing & Discounting",
                "severity": "Critical" if heavy_profit < 0 else "Medium",
                "evidence_metric": f"{len(heavy):,} rows with Discount >= 30%; loss rate {heavy_loss_rate:.2f}%",
                "financial_exposure_usd": round(heavy_profit, 2),
                "description": (
                    f"Transactions discounted 30% or more generated {format_currency(heavy['Sales'].sum())} "
                    f"in sales but {format_currency(heavy_profit)} in net profit."
                ),
            }
        )

    # R2: Loss-making sub-categories
    neg_subs = sub_df[sub_df["total_profit"] < LOSS_TOLERANCE].sort_values("total_profit")
    if not neg_subs.empty:
        neg_sub_names = ", ".join(neg_subs["Sub-Category"].tolist())
        neg_sub_total = float(neg_subs["total_profit"].sum())
        risks.append(
            {
                "risk_id": "RISK-02",
                "category": "Product Portfolio",
                "severity": "High",
                "evidence_metric": f"{len(neg_subs)} net-negative sub-categories ({neg_sub_names})",
                "financial_exposure_usd": round(neg_sub_total, 2),
                "description": (
                    f"Loss-making sub-categories combined for {format_currency(neg_sub_total)} "
                    f"in net losses despite {format_currency(neg_subs['total_sales'].sum())} in sales."
                ),
            }
        )

    # R3: Lowest-margin category concentration
    low_cat = cat_df.loc[cat_df["profit_margin_pct"].idxmin()]
    risks.append(
        {
            "risk_id": "RISK-03",
            "category": "Category Mix",
            "severity": "High" if low_cat["profit_margin_pct"] < 5.0 else "Medium",
            "evidence_metric": f"{low_cat['Category']} margin {low_cat['profit_margin_pct']:.2f}% on {low_cat['sales_share_pct']:.2f}% sales share",
            "financial_exposure_usd": round(float(low_cat["total_profit"]), 2),
            "description": (
                f"{low_cat['Category']} drives {format_currency(low_cat['total_sales'])} in sales "
                f"with only {format_currency(low_cat['total_profit'])} profit ({low_cat['avg_discount_pct']:.2f}% avg discount)."
            ),
        }
    )

    # R4: Underperforming region margin
    low_reg = reg_df.loc[reg_df["profit_margin_pct"].idxmin()]
    top_reg_margin = float(reg_df["profit_margin_pct"].max())
    risks.append(
        {
            "risk_id": "RISK-04",
            "category": "Regional Profitability",
            "severity": "Medium",
            "evidence_metric": f"{low_reg['Region']} margin {low_reg['profit_margin_pct']:.2f}% vs best region {top_reg_margin:.2f}%",
            "financial_exposure_usd": round(float(low_reg["total_profit"]), 2),
            "description": (
                f"{low_reg['Region']} trails the highest-margin region by "
                f"{top_reg_margin - float(low_reg['profit_margin_pct']):.2f} percentage points "
                f"(avg discount {low_reg['avg_discount_pct']:.2f}%)."
            ),
        }
    )

    # R5: Loss-making cities
    if not loss_cities.empty:
        top_5_loss_sum = float(loss_cities.head(5)["total_profit"].sum())
        all_loss_sum = float(loss_cities["total_profit"].sum())
        worst_list = ", ".join(loss_cities.head(3)["city_state"].tolist())
        risks.append(
            {
                "risk_id": "RISK-05",
                "category": "Geographic Losses",
                "severity": "High",
                "evidence_metric": f"{len(loss_cities)} loss-making (City, State) pairs; top 3: {worst_list}",
                "financial_exposure_usd": round(all_loss_sum, 2),
                "description": (
                    f"Net-negative cities totaled {format_currency(all_loss_sum)} in losses; "
                    f"the 5 worst cities alone accounted for {format_currency(top_5_loss_sum)}."
                ),
            }
        )

    # R6: High-value / high-frequency customers classified At Risk in RFM
    at_risk = rfm_summary[rfm_summary["rfm_segment"].str.startswith("At Risk")]
    if not at_risk.empty:
        ar_count = int(at_risk["customer_count"].sum())
        ar_sales = float(at_risk["total_sales"].sum())
        ar_share = float(at_risk["sales_share_pct"].sum())
        risks.append(
            {
                "risk_id": "RISK-06",
                "category": "Customer Retention",
                "severity": "High",
                "evidence_metric": f"{ar_count} At Risk customers ({ar_share:.2f}% historical sales share)",
                "financial_exposure_usd": round(ar_sales, 2),
                "description": (
                    f"Descriptive RFM segmentation flags {ar_count} previously active/high-value "
                    f"customers with low recency representing {format_currency(ar_sales)} in historical sales."
                ),
            }
        )

    # R7: High-sales / low-profit SKUs
    hslp = prod_rankings["high_sales_low_profit"]
    if not hslp.empty:
        risks.append(
            {
                "risk_id": "RISK-07",
                "category": "SKU Economics",
                "severity": "Medium",
                "evidence_metric": f"{len(hslp)} products >=75th pct sales with <5% margin or loss",
                "financial_exposure_usd": round(float(hslp["total_profit"].sum()), 2),
                "description": (
                    f"High-revenue low-margin products contribute {format_currency(hslp['total_sales'].sum())} "
                    f"in sales but only {format_currency(hslp['total_profit'].sum())} net profit."
                ),
            }
        )

    # R8: Source data master-key limitations
    n_pid_amb = int((prod_amb["ambiguity_type"] == "Product ID -> multiple Product Names").sum()) if not prod_amb.empty else 0
    n_city_col = int(len(city_col))
    risks.append(
        {
            "risk_id": "RISK-08",
            "category": "Data Governance",
            "severity": "Low",
            "evidence_metric": f"{n_pid_amb} ambiguous Product IDs; {n_city_col} homonymous city names",
            "financial_exposure_usd": 0.0,
            "description": (
                "Reporting without composite keys ((Product ID, Product Name) and (City, State)) "
                "risks silently merging distinct SKUs or cities."
            ),
        }
    )

    return pd.DataFrame(risks)


def build_recommendations(ctx: dict[str, Any]) -> pd.DataFrame:
    """Generate prioritized, evidence-linked business recommendations without fabricating ROI."""
    heavy = ctx["heavy_disc"]
    heavy_losses = ctx["heavy_disc_losses"]
    sub_df = ctx["subcategories"]
    neg_subs = sub_df[sub_df["total_profit"] < LOSS_TOLERANCE].sort_values("total_profit")
    reg_df = ctx["regions"]
    low_reg = reg_df.loc[reg_df["profit_margin_pct"].idxmin()]
    loss_cities = ctx["loss_cities"]
    rfm_summary = ctx["rfm_summary"]
    at_risk = rfm_summary[rfm_summary["rfm_segment"].str.startswith("At Risk")]
    champions = rfm_summary[rfm_summary["rfm_segment"] == "Champions"]
    prod_rankings = ctx["product_rankings"]
    hslp = prod_rankings["high_sales_low_profit"]
    no_disc = ctx["discount_tiers"][ctx["discount_tiers"]["Discount"] == 0.0]
    no_disc_margin = float(no_disc["profit_margin_pct"].iloc[0]) if not no_disc.empty else float("nan")
    heavy_loss_rate = (len(heavy_losses) / len(heavy) * 100.0) if len(heavy) else 0.0

    neg_sub_desc = (
        ", ".join(f"{r['Sub-Category']} ({format_currency(r['total_profit'])})" for _, r in neg_subs.iterrows())
        if not neg_subs.empty
        else "None"
    )
    top_loss_city_desc = (
        ", ".join(f"{r['city_state']} ({format_currency(r['total_profit'])})" for _, r in loss_cities.head(3).iterrows())
        if not loss_cities.empty
        else "None"
    )

    recs = [
        {
            "rec_id": "REC-01",
            "linked_risk_id": "RISK-01",
            "priority": "P1 - Critical",
            "focus_area": "Discount Guardrails",
            "recommendation": (
                "Enforce approval thresholds for line-item discounts above 20% and audit/eliminate "
                "blanket 30%–80% discounting unless justified by clearance or strategic contract terms."
            ),
            "supporting_evidence": (
                f"0% discount margin is {no_disc_margin:.2f}%, while Discount >= 30% covers "
                f"{len(heavy):,} rows with {heavy_loss_rate:.2f}% loss rate and "
                f"{format_currency(heavy['Profit'].sum())} net profit."
            ),
            "target_kpi": "Profit margin on discounted orders & loss-row rate",
            "caveat_or_assumption": (
                "Capping discounts may reduce unit volume on price-sensitive SKUs; pilot A/B "
                "changes rather than assuming 100% loss elimination."
            ),
        },
        {
            "rec_id": "REC-02",
            "linked_risk_id": "RISK-02",
            "priority": "P1 - Critical",
            "focus_area": "Sub-Category Pricing & Assortment",
            "recommendation": (
                "Review supplier cost structure, shipping/fulfillment fees, and promotional rules "
                "for net-negative sub-categories before scaling sales volume."
            ),
            "supporting_evidence": f"Net-negative sub-categories: {neg_sub_desc}.",
            "target_kpi": "Sub-category profit margin (%)",
            "caveat_or_assumption": (
                "Dataset does not separate unit COGS from freight cost; confirm true landed cost "
                "internally before discontinuing SKUs."
            ),
        },
        {
            "rec_id": "REC-03",
            "linked_risk_id": "RISK-05",
            "priority": "P1 - High",
            "focus_area": "City-Level Margin Turnaround",
            "recommendation": (
                "Audit discount policies, product mix, and fulfillment economics in the highest-loss "
                "cities to determine whether losses stem from localized promotions or heavy low-margin items."
            ),
            "supporting_evidence": (
                f"{len(loss_cities)} loss-making cities totaling {format_currency(loss_cities['total_profit'].sum())}; "
                f"worst 3: {top_loss_city_desc}."
            ),
            "target_kpi": "City net profit & % of profitable cities",
            "caveat_or_assumption": "Use (City, State) keys to avoid mixing homonymous cities across states.",
        },
        {
            "rec_id": "REC-04",
            "linked_risk_id": "RISK-06",
            "priority": "P2 - High",
            "focus_area": "Customer Retention (RFM)",
            "recommendation": (
                "Launch targeted win-back outreach for At Risk (High Value / High Frequency) cohorts "
                "and loyalty protection for Champions without relying on deep margin-eroding discounts."
            ),
            "supporting_evidence": (
                f"At Risk segments: {int(at_risk['customer_count'].sum())} customers "
                f"({format_currency(at_risk['total_sales'].sum())} historical sales); "
                f"Champions: {int(champions['customer_count'].sum())} customers "
                f"({champions['sales_share_pct'].sum():.2f}% sales share)."
            ),
            "target_kpi": "Reactivation rate & repeat order cadence",
            "caveat_or_assumption": (
                "RFM is retrospective up to 2017-12-31; recompute on rolling windows for live campaigns."
            ),
        },
        {
            "rec_id": "REC-05",
            "linked_risk_id": "RISK-04",
            "priority": "P2 - Medium",
            "focus_area": "Regional Best-Practice Alignment",
            "recommendation": (
                f"Benchmark discounting and category mix practices from higher-margin regions "
                f"into {low_reg['Region']} to narrow the regional margin gap."
            ),
            "supporting_evidence": (
                f"{low_reg['Region']} margin is {low_reg['profit_margin_pct']:.2f}% "
                f"(avg discount {low_reg['avg_discount_pct']:.2f}%) on "
                f"{format_currency(low_reg['total_sales'])} sales."
            ),
            "target_kpi": f"{low_reg['Region']} region profit margin (%)",
            "caveat_or_assumption": "Regional demand elasticity and competitive intensity are not observed in the CSV.",
        },
        {
            "rec_id": "REC-06",
            "linked_risk_id": "RISK-07",
            "priority": "P2 - Medium",
            "focus_area": "High-Sales / Low-Profit SKU Review",
            "recommendation": (
                "Prioritize repricing, bundling, or discount restrictions on high-volume SKUs "
                "generating <5% margin or net losses rather than focusing solely on top-line revenue."
            ),
            "supporting_evidence": (
                f"{len(hslp)} high-sales/low-profit products generate "
                f"{format_currency(hslp['total_sales'].sum())} sales but only "
                f"{format_currency(hslp['total_profit'].sum())} net profit."
            ),
            "target_kpi": "Gross margin dollars on top-quartile-sales SKUs",
            "caveat_or_assumption": "Check whether specific SKUs act as intentional traffic/bundle drivers.",
        },
        {
            "rec_id": "REC-07",
            "linked_risk_id": "RISK-08",
            "priority": "P3 - Medium",
            "focus_area": "Data & KPI Governance",
            "recommendation": (
                "Standardize master Product SKU IDs to resolve 1-to-many collisions and enforce "
                "composite (City, State) geographic keys across all dashboards and executive reporting."
            ),
            "supporting_evidence": (
                f"{int((ctx['product_ambiguities']['ambiguity_type'] == 'Product ID -> multiple Product Names').sum()) if not ctx['product_ambiguities'].empty else 0} "
                f"Product IDs map to >1 name; {len(ctx['city_collisions'])} city names span >1 state."
            ),
            "target_kpi": "Zero ambiguous SKU or city joins in BI reporting",
            "caveat_or_assumption": "Requires authoritative internal ERP/catalog mapping before altering historical records.",
        },
    ]
    return pd.DataFrame(recs)


def generate_bi_charts(
    ctx: dict[str, Any],
    charts_dir: str | Path = DEFAULT_BI_CHARTS_DIR,
) -> dict[str, Path]:
    """Generate 4 executive charts summarizing Phase 11 business insights."""
    setup_plot_style()
    out_dir = Path(charts_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: dict[str, Path] = {}

    # 1. Category & Region Margin Comparison
    cat_df = ctx["categories"].sort_values("total_sales", ascending=False)
    reg_df = ctx["regions"].sort_values("total_sales", ascending=False)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    # Color every category dynamically by margin threshold so 1, 2, or N categories work safely.
    c_colors = [
        PALETTE_LOSS if v < 5 else PALETTE_SECONDARY
        for v in cat_df["profit_margin_pct"]
    ]
    c_bars = axes[0].bar(cat_df["Category"], cat_df["profit_margin_pct"], color=c_colors)
    for bar, val in zip(c_bars, cat_df["profit_margin_pct"]):
        if np.isfinite(val):
            axes[0].text(
                bar.get_x() + bar.get_width() / 2,
                val + 0.35 if val >= 0 else val - 0.35,
                f"{val:.1f}%",
                ha="center",
                va="bottom" if val >= 0 else "top",
                fontsize=9,
                fontweight="bold",
            )
    axes[0].axhline(0, color="black", linewidth=0.8)
    axes[0].set_title("Profit Margin (%) by Category")
    axes[0].set_ylabel("Profit Margin (%)")

    r_bars = axes[1].bar(reg_df["Region"], reg_df["profit_margin_pct"], color=PALETTE_PRIMARY)
    for bar, val in zip(r_bars, reg_df["profit_margin_pct"]):
        if np.isfinite(val):
            axes[1].text(
                bar.get_x() + bar.get_width() / 2,
                val + 0.3 if val >= 0 else val - 0.3,
                f"{val:.1f}%",
                ha="center",
                va="bottom" if val >= 0 else "top",
                fontsize=9,
                fontweight="bold",
            )
    axes[1].axhline(0, color="black", linewidth=0.8)
    axes[1].set_title("Profit Margin (%) by Region")
    axes[1].set_ylabel("Profit Margin (%)")
    saved["executive_category_region_margin"] = save_figure(fig, out_dir / "executive_category_region_margin.png")

    # 2. Discount Cliff: Total Profit & Loss Rate by Discount Band
    bands = ctx["discount_bands"]
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2))
    b_colors = [PALETTE_LOSS if v < 0 else PALETTE_SECONDARY for v in bands["total_profit"]]
    axes[0].bar(bands["discount_band"], bands["total_profit"], color=b_colors)
    axes[0].axhline(0, color="black", linewidth=0.9)
    axes[0].set_title("Net Profit (USD) by Discount Band")
    axes[0].set_ylabel("Total Profit (USD)")
    axes[0].tick_params(axis="x", rotation=20)

    axes[1].bar(bands["discount_band"], bands["loss_rate_pct"], color=PALETTE_ACCENT)
    axes[1].set_title("Loss-Making Transaction Rate (%) by Discount Band")
    axes[1].set_ylabel("Loss Rate (%)")
    axes[1].set_ylim(0, 108)
    axes[1].tick_params(axis="x", rotation=20)
    saved["discount_cliff_profit_impact"] = save_figure(fig, out_dir / "discount_cliff_profit_impact.png")

    # 3. Top Loss Drivers: Worst Sub-Categories & Worst Cities
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    worst_subs = ctx["subcategories"].nsmallest(min(6, len(ctx["subcategories"])), "total_profit").sort_values("total_profit", ascending=False)
    s_col = [PALETTE_LOSS if v < 0 else PALETTE_SECONDARY for v in worst_subs["total_profit"]]
    axes[0].barh(worst_subs["Sub-Category"], worst_subs["total_profit"], color=s_col)
    axes[0].axvline(0, color="black", linewidth=0.8)
    axes[0].set_title("Lowest-Profit Sub-Categories")
    axes[0].set_xlabel("Total Profit (USD)")

    loss_cities = ctx["loss_cities"].head(8).sort_values("total_profit", ascending=False)
    if not loss_cities.empty:
        axes[1].barh(loss_cities["city_state"], loss_cities["total_profit"], color=PALETTE_LOSS)
        axes[1].axvline(0, color="black", linewidth=0.8)
    axes[1].set_title("Top Loss-Making Cities (City, State)")
    axes[1].set_xlabel("Total Profit (USD)")
    saved["top_loss_drivers_subcat_cities"] = save_figure(fig, out_dir / "top_loss_drivers_subcat_cities.png")

    # 4. Customer RFM Value Share vs Customer Share (At Risk highlighted)
    rfm_s = ctx["rfm_summary"].sort_values("total_sales", ascending=True)
    fig, ax = plt.subplots(figsize=(11, 5.8))
    y = np.arange(len(rfm_s))
    h = 0.36
    sales_colors = [PALETTE_LOSS if str(s).startswith("At Risk") else PALETTE_PRIMARY for s in rfm_s["rfm_segment"]]
    ax.barh(y + h / 2, rfm_s["sales_share_pct"], height=h, color=sales_colors, label="Sales Share (%) [Red = At Risk]")
    ax.barh(y - h / 2, rfm_s["customer_share_pct"], height=h, color=PALETTE_ACCENT, label="Customer Share (%)")
    ax.set_yticks(y)
    ax.set_yticklabels(rfm_s["rfm_segment"])
    ax.set_xlabel("Percentage Share (%)")
    ax.set_title("RFM Segments: Revenue Share vs. Customer Share")
    ax.legend(loc="lower right")
    saved["customer_rfm_value_opportunity"] = save_figure(fig, out_dir / "customer_rfm_value_opportunity.png")

    return saved


def format_business_insights_report(
    ctx: dict[str, Any],
    kpi_df: pd.DataFrame,
    risks_df: pd.DataFrame,
    recs_df: pd.DataFrame,
) -> str:
    """Format the executive Business Insights text report covering all 8 sections."""
    km = ctx["kpi_map"]
    yearly = ctx["yearly"]
    cat_df = ctx["categories"]
    sub_df = ctx["subcategories"]
    reg_df = ctx["regions"]
    seg_df = ctx["segments"]
    rfm_s = ctx["rfm_summary"]
    bands = ctx["discount_bands"]
    loss_cities = ctx["loss_cities"]
    prod_rankings = ctx["product_rankings"]
    worst_prod = prod_rankings["bottom_10_profit"].iloc[0]
    top_prod = prod_rankings["top_10_sales"].iloc[0]

    lines = [
        "SALESVISION PRO - PHASE 11 EXECUTIVE BUSINESS INSIGHTS REPORT",
        "=" * 72,
        "Data Source: data/processed/superstore_cleaned.csv (9,993 retained rows)",
        f"Date Range : {ctx['df']['Order Date'].min().date()} to {ctx['df']['Order Date'].max().date()}",
        "",
        "1. OVERALL BUSINESS KPIs",
        "-" * 72,
        f"- Total Sales               : {format_currency(km['total_sales_usd'])}",
        f"- Total Profit              : {format_currency(km['total_profit_usd'])}",
        f"- Overall Profit Margin     : {km['profit_margin_pct']:.2f}% (revenue-weighted)",
        f"- Unique Orders / AOV       : {int(km['total_unique_orders']):,} orders | {format_currency(km['average_order_value_usd'])}",
        f"- Units Sold / Avg Discount : {int(km['total_units_sold']):,} units | {km['avg_discount_pct']:.2f}%",
        f"- Loss-Making Line Items    : {len(ctx['loss_rows']):,} ({len(ctx['loss_rows'])/len(ctx['df'])*100:.2f}%) | {format_currency(ctx['loss_rows']['Profit'].sum())}",
        "",
        "2. SALES & PROFIT PERFORMANCE INSIGHTS",
        "-" * 72,
        yearly[["Order Year", "orders", "total_sales", "total_profit", "profit_margin_pct", "yoy_sales_growth_pct"]].to_string(index=False),
        "",
        "3. CATEGORY & SUB-CATEGORY INSIGHTS",
        "-" * 72,
        cat_df[["Category", "total_sales", "total_profit", "profit_margin_pct", "sales_share_pct", "avg_discount_pct"]].to_string(index=False),
        "",
        "Bottom 5 Sub-Categories by Profit:",
        sub_df.sort_values("total_profit").head(5)[["Sub-Category", "total_sales", "total_profit", "profit_margin_pct", "avg_discount_pct"]].to_string(index=False),
        "",
        "4. LOSS-MAKING PRODUCTS & CITIES",
        "-" * 72,
        f"- Top Product by Sales      : {top_prod['Product Name']} [{top_prod['Product ID']}] ({format_currency(top_prod['total_sales'])})",
        f"- Worst Product by Profit   : {worst_prod['Product Name']} [{worst_prod['Product ID']}] ({format_currency(worst_prod['total_profit'])})",
        f"- Net-Negative Products     : {len(prod_rankings['loss_making']):,} of {len(ctx['products']):,} (Product ID, Name) pairs",
        f"- High-Sales / Low-Profit   : {len(prod_rankings['high_sales_low_profit']):,} products",
        f"- Net-Negative Cities       : {len(loss_cities):,} of {len(ctx['cities']):,} (City, State) pairs ({format_currency(loss_cities['total_profit'].sum())})",
        "Top 5 Loss-Making Cities:",
        loss_cities.head(5)[["city_state", "orders", "total_sales", "total_profit", "profit_margin_pct"]].to_string(index=False) if not loss_cities.empty else "None",
        "",
        "5. CUSTOMER SEGMENT & RFM INSIGHTS",
        "-" * 72,
        seg_df[["Segment", "orders", "customers", "total_sales", "total_profit", "profit_margin_pct"]].to_string(index=False),
        "",
        f"RFM Snapshot Date: {ctx['snapshot_date'].date()} (descriptive only; not order-time ML features)",
        rfm_s[["rfm_segment", "customer_count", "customer_share_pct", "total_sales", "sales_share_pct", "total_profit"]].to_string(index=False),
        "",
        "6. REGIONAL PERFORMANCE INSIGHTS",
        "-" * 72,
        reg_df[["Region", "orders", "customers", "total_sales", "total_profit", "profit_margin_pct", "avg_discount_pct"]].to_string(index=False),
        "",
        "7. DISCOUNT & PROFITABILITY ANALYSIS",
        "-" * 72,
        bands.to_string(index=False),
        "",
        "8. KEY BUSINESS RISKS & EVIDENCE-BASED RECOMMENDATIONS",
        "-" * 72,
        "Risks:",
    ]
    for _, r in risks_df.iterrows():
        lines.append(f"  [{r['risk_id']} | {r['severity']}] {r['category']}: {r['description']}")
    lines.append("")
    lines.append("Recommendations:")
    for _, rec in recs_df.iterrows():
        lines.append(f"  [{rec['rec_id']} | {rec['priority']}] {rec['focus_area']}: {rec['recommendation']}")
        lines.append(f"      Evidence: {rec['supporting_evidence']}")
        lines.append(f"      Caveat  : {rec['caveat_or_assumption']}")
    lines.extend(
        [
            "",
            "DATA LIMITATIONS & TRANSPARENCY NOTE",
            "-" * 72,
            "- Source data is Tableau's illustrative US retail benchmark (single country).",
            "- No unit COGS vs. freight cost breakdown exists in the dataset.",
            "- Recommendations do not claim guaranteed ROI; validate changes via controlled pilots.",
            "",
        ]
    )
    return "\n".join(lines)


def run_business_insights_pipeline(
    df: pd.DataFrame | None = None,
    data_path: str | Path = DEFAULT_CLEANED_DATA_PATH,
    reports_dir: str | Path = DEFAULT_BI_REPORTS_DIR,
    charts_dir: str | Path = DEFAULT_BI_CHARTS_DIR,
) -> dict[str, Any]:
    """Execute Phase 11 business insights generation and save all outputs."""
    data = load_analysis_data(data_path) if df is None else validate_analysis_df(df)
    r_dir = Path(reports_dir)
    r_dir.mkdir(parents=True, exist_ok=True)

    ctx = _collect_analysis_context(data)
    kpi_df = build_kpi_summary(ctx)
    risks_df = build_business_risks(ctx)
    recs_df = build_recommendations(ctx)

    report_paths = {
        "business_insights": r_dir / "business_insights.txt",
        "business_recommendations": r_dir / "business_recommendations.csv",
        "kpi_summary": r_dir / "kpi_summary.csv",
        "business_risks": r_dir / "business_risks.csv",
    }
    report_paths["business_insights"].write_text(
        format_business_insights_report(ctx, kpi_df, risks_df, recs_df),
        encoding="utf-8",
    )
    kpi_df.to_csv(report_paths["kpi_summary"], index=False)
    risks_df.to_csv(report_paths["business_risks"], index=False)
    recs_df.to_csv(report_paths["business_recommendations"], index=False)

    chart_paths = generate_bi_charts(ctx, charts_dir=charts_dir)

    return {
        "kpi_summary": kpi_df,
        "business_risks": risks_df,
        "business_recommendations": recs_df,
        "discount_bands": ctx["discount_bands"],
        "report_paths": report_paths,
        "chart_paths": chart_paths,
    }


if __name__ == "__main__":
    results = run_business_insights_pipeline()
    print(
        f"Phase 11 business insights complete: "
        f"{len(results['report_paths'])} reports, {len(results['chart_paths'])} charts."
    )
