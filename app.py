"""SalesVision Pro – Executive Business Intelligence Web Application.

Redesigned with a clean corporate BI aesthetic (light-blue canvas, dark navy
sidebar, Inter typography, white rounded cards, blue/teal/purple accents).
Reuses all verified ``src/`` analytics modules directly with zero duplicated
business logic and preserves the independent CLI pipeline (``main.py``).

Launch command:
    streamlit run app.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.app_helpers import (
    DEMO_DATASET_LABEL,
    df_to_csv_bytes,
    filter_sales_data,
    get_kpi_dict,
    load_default_dataset,
    safe_forecast_horizon,
    text_to_bytes,
    validate_and_clean_uploaded_csv,
)
from src.business_insights import (
    _collect_analysis_context,
    build_business_risks,
    build_kpi_summary,
    build_recommendations,
    compute_discount_band_summary,
    format_business_insights_report,
)
from src.city_analysis import (
    compute_city_performance,
    compute_homonymous_city_collisions,
    compute_state_region_comparison,
)
from src.customer_analysis import (
    compute_customer_loss_transactions,
    compute_customer_metrics,
    compute_rfm_segmentation,
)
from src.forecasting import build_monthly_sales_series, evaluate_forecast_models
from src.product_analysis import (
    compute_category_subcategory_performance,
    compute_product_id_name_ambiguities,
    compute_product_performance,
    compute_product_rankings,
)
from src.sales_analysis import (
    _aggregate_sales_group,
    compute_discount_quantity_impact,
    compute_time_sales_tables,
)
from src.ui_components import (
    AMBER,
    BLUE,
    PURPLE,
    ROSE,
    TEAL,
    apply_chart_theme,
    compute_yoy_kpi_deltas,
    inject_global_css,
    render_header,
    render_insight_card,
    render_kpi_card,
    render_section_header,
    render_sidebar_brand,
    render_sidebar_footer,
)

# ---------------------------------------------------------------------------
# Configuration & Design System
# ---------------------------------------------------------------------------
PAGES: tuple[str, ...] = (
    "Executive Overview",
    "Sales & Trends",
    "Product Performance",
    "Customer & RFM",
    "City & Regional",
    "Sales Forecasting",
    "Insights & Reports",
)

PAGE_SUBTITLES: dict[str, str] = {
    "Executive Overview": "Retail Intelligence & Predictive Analytics",
    "Sales & Trends": "Time-Series Revenue, Margin & Discount Diagnostics",
    "Product Performance": "Category, Sub-Category & SKU Profitability",
    "Customer & RFM": "Purchasing Behavior & Descriptive RFM Segmentation",
    "City & Regional": "City-State Market Profitability & Regional Benchmarks",
    "Sales Forecasting": "Chronological Monthly Forecasting & Error Comparison",
    "Insights & Reports": "Evidence-Based Findings, Risks & Downloadable Reports",
}

st.set_page_config(
    page_title="SalesVision Pro | Retail Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_global_css()


@st.cache_data(show_spinner=False)
def _cached_default_data() -> tuple[pd.DataFrame, str]:
    return load_default_dataset()


@st.cache_data(show_spinner=False)
def _cached_uploaded_data(
    file_bytes: bytes, filename: str
) -> tuple[pd.DataFrame, pd.DataFrame, dict, str]:
    return validate_and_clean_uploaded_csv(file_bytes, filename)


# ---------------------------------------------------------------------------
# Sidebar: Brand, Navigation, Upload, Global Filters & Footer
# ---------------------------------------------------------------------------
with st.sidebar:
    render_sidebar_brand()
    page = st.radio(
        "Navigation",
        PAGES,
        index=0,
        label_visibility="collapsed",
    )

    st.divider()
    st.markdown("**Data Source**")
    uploaded_file = st.file_uploader(
        "Upload sales CSV",
        type=["csv"],
        help="21-column Superstore schema (UTF-8, cp1252, or latin1).",
    )

    upload_info: dict | None = None
    data_label = ""
    base_df: pd.DataFrame | None = None

    if uploaded_file is not None:
        try:
            base_df, audit_df, upload_metrics, enc_used = _cached_uploaded_data(
                uploaded_file.getvalue(), uploaded_file.name
            )
            data_label = f"Uploaded: {uploaded_file.name}"
            upload_info = {"metrics": upload_metrics, "audit": audit_df, "encoding": enc_used}
            st.success(
                f"Loaded {upload_metrics['retained_row_count']:,} rows "
                f"({upload_metrics['removed_row_count']} dup removed)."
            )
        except Exception as exc:
            st.error(f"Validation failed: {exc}")
            st.caption("Using default dataset instead.")

    if base_df is None:
        try:
            base_df, data_label = _cached_default_data()
        except FileNotFoundError as exc:
            st.error(str(exc))
            st.stop()

    st.divider()
    st.markdown("**Global Filters**")
    min_d = base_df["Order Date"].min().date()
    max_d = base_df["Order Date"].max().date()
    date_selection = st.date_input(
        "Order Date Range",
        value=(min_d, max_d),
        min_value=min_d,
        max_value=max_d,
    )
    if isinstance(date_selection, tuple) and len(date_selection) == 2:
        date_range = (date_selection[0], date_selection[1])
    elif isinstance(date_selection, (list, tuple)) and len(date_selection) == 1:
        date_range = (date_selection[0], max_d)
    else:
        date_range = (date_selection, date_selection)

    all_regions = sorted(base_df["Region"].dropna().unique().tolist())
    all_categories = sorted(base_df["Category"].dropna().unique().tolist())
    all_segments = sorted(base_df["Segment"].dropna().unique().tolist())

    sel_regions = st.multiselect("Region", all_regions, default=all_regions)
    sel_categories = st.multiselect("Category", all_categories, default=all_categories)
    sel_segments = st.multiselect("Segment", all_segments, default=all_segments)

    render_sidebar_footer()

# ---------------------------------------------------------------------------
# Filter Application & Header
# ---------------------------------------------------------------------------
filtered_df = filter_sales_data(
    base_df,
    date_range=date_range,
    regions=sel_regions,
    categories=sel_categories,
    segments=sel_segments,
)
is_demo = data_label == DEMO_DATASET_LABEL
render_header(page, PAGE_SUBTITLES[page], data_label, len(filtered_df), is_demo)

if is_demo:
    st.info(
        "**Demo Mode Active:** Displaying deterministic **synthetic demo data** (2021–2024) "
        "because the restricted Sample Superstore CSV is not bundled. Upload a valid CSV in the "
        "sidebar to analyze real transactions."
    )

if filtered_df.empty:
    st.warning(
        "No transactions match the active filters. Widen the Order Date Range or select at least "
        "one Region, Category, and Segment."
    )
    st.stop()

kpi_map = get_kpi_dict(filtered_df)
yoy_deltas = compute_yoy_kpi_deltas(filtered_df)

# ---------------------------------------------------------------------------
# Page 1: Executive Overview
# ---------------------------------------------------------------------------
if page == "Executive Overview":
    c1, c2, c3, c4 = st.columns(4)
    s_d = yoy_deltas["sales"]
    p_d = yoy_deltas["profit"]
    o_d = yoy_deltas["orders"]
    m_d = yoy_deltas["margin"]

    with c1:
        render_kpi_card(
            "Total Sales",
            f"${kpi_map['total_sales_usd']:,.2f}",
            "sales",
            BLUE,
            "#EFF6FF",
            subtitle=f"{int(kpi_map['total_units_sold']):,} units sold",
            trend_text=s_d[0] if s_d else None,
            trend_positive=s_d[1] if s_d else None,
        )
    with c2:
        p_neg = kpi_map["total_profit_usd"] < 0
        render_kpi_card(
            "Total Profit",
            f"${kpi_map['total_profit_usd']:,.2f}",
            "profit",
            ROSE if p_neg else TEAL,
            "#FFF1F2" if p_neg else "#F0FDFA",
            subtitle=f"Avg discount {kpi_map['avg_discount_pct']:.1f}%",
            trend_text=p_d[0] if p_d else None,
            trend_positive=p_d[1] if p_d else None,
        )
    with c3:
        render_kpi_card(
            "Total Orders",
            f"{int(kpi_map['total_unique_orders']):,}",
            "orders",
            PURPLE,
            "#F5F3FF",
            subtitle=f"AOV ${kpi_map['average_order_value_usd']:,.2f}",
            trend_text=o_d[0] if o_d else None,
            trend_positive=o_d[1] if o_d else None,
        )
    with c4:
        m_low = kpi_map["profit_margin_pct"] < 5
        render_kpi_card(
            "Profit Margin",
            f"{kpi_map['profit_margin_pct']:.2f}%",
            "margin",
            ROSE if m_low else BLUE,
            "#FFF1F2" if m_low else "#EFF6FF",
            subtitle=f"{int(kpi_map['total_unique_customers']):,} customers",
            trend_text=m_d[0] if m_d else None,
            trend_positive=m_d[1] if m_d else None,
        )

    st.write("")
    yearly, quarterly, monthly = compute_time_sales_tables(filtered_df)
    cat_df, _ = compute_category_subcategory_performance(filtered_df)
    reg_df = _aggregate_sales_group(filtered_df, ["Region"]).sort_values("total_sales", ascending=False)
    prod_df = compute_product_performance(filtered_df)
    prod_rankings = compute_product_rankings(prod_df)

    # Section A: Sales & Profit Trend (with Monthly / Quarterly / Yearly control)
    with st.container(border=True):
        tc_left, tc_right = st.columns([3, 1.4])
        with tc_left:
            render_section_header(
                "Sales & Profit Trend",
                "Revenue and net profit trajectory across the selected period",
            )
        with tc_right:
            ov_gran = st.segmented_control(
                "Trend Granularity",
                ["Monthly", "Quarterly", "Yearly"],
                default="Monthly",
                label_visibility="collapsed",
            )
        if ov_gran == "Yearly":
            t_df, x_col = yearly, "Order Year"
        elif ov_gran == "Quarterly":
            t_df, x_col = quarterly, "Year-Quarter"
        else:
            t_df, x_col = monthly, "Year-Month"

        fig_trend = go.Figure()
        fig_trend.add_trace(
            go.Scatter(
                x=t_df[x_col].astype(str),
                y=t_df["total_sales"],
                name="Sales ($)",
                mode="lines+markers",
                line=dict(color=BLUE, width=2.5),
                marker=dict(size=5),
                fill="tozeroy",
                fillcolor="rgba(37, 99, 235, 0.08)",
            )
        )
        fig_trend.add_trace(
            go.Scatter(
                x=t_df[x_col].astype(str),
                y=t_df["total_profit"],
                name="Profit ($)",
                mode="lines+markers",
                line=dict(color=TEAL, width=2.2),
                marker=dict(size=5),
            )
        )
        st.plotly_chart(
            apply_chart_theme(fig_trend, height=320, yaxis_title="USD"),
            width="stretch",
        )

    # Sections B & C: Category Profit Margin + Regional Performance
    col_b, col_c = st.columns(2)
    with col_b:
        with st.container(border=True):
            render_section_header("Category Profit Margin", "Revenue-weighted margin (%) by category")
            cat_colors = [ROSE if v < 5 else TEAL for v in cat_df["profit_margin_pct"]]
            fig_cat = go.Figure(
                go.Bar(
                    x=cat_df["Category"],
                    y=cat_df["profit_margin_pct"],
                    marker_color=cat_colors,
                    marker_cornerradius=6,
                    text=[f"{v:.1f}%" for v in cat_df["profit_margin_pct"]],
                    textposition="outside",
                )
            )
            fig_cat.add_hline(y=0, line_color="#CBD5E1", line_width=1)
            st.plotly_chart(
                apply_chart_theme(fig_cat, height=300, show_legend=False, yaxis_title="Margin (%)"),
                width="stretch",
            )
    with col_c:
        with st.container(border=True):
            render_section_header("Regional Performance", "Sales and profit comparison across regions")
            fig_reg = go.Figure()
            fig_reg.add_bar(x=reg_df["Region"], y=reg_df["total_sales"], name="Sales ($)", marker_color=BLUE)
            fig_reg.add_bar(x=reg_df["Region"], y=reg_df["total_profit"], name="Profit ($)", marker_color=PURPLE)
            fig_reg.update_layout(barmode="group")
            st.plotly_chart(
                apply_chart_theme(fig_reg, height=300, yaxis_title="USD"),
                width="stretch",
            )

    # Sections D & E: Top 10 Products + Key Business Insights
    col_d, col_e = st.columns([1.45, 1.0])
    with col_d:
        with st.container(border=True):
            hd_l, hd_r = st.columns([2.2, 1.1])
            with hd_l:
                render_section_header("Top 10 Products", "Leading SKUs grouped by (Product ID, Name)")
            with hd_r:
                ov_rank_metric = st.radio(
                    "Metric",
                    ["Sales", "Profit"],
                    horizontal=True,
                    label_visibility="collapsed",
                )
            rank_df = (
                prod_rankings["top_10_sales" if ov_rank_metric == "Sales" else "top_10_profit"]
                [["Product Name", "Category", "Sub-Category", "total_sales", "total_profit", "profit_margin_pct"]]
                .copy()
                .rename(
                    columns={
                        "total_sales": "Sales ($)",
                        "total_profit": "Profit ($)",
                        "profit_margin_pct": "Margin (%)",
                    }
                )
            )
            st.dataframe(rank_df, width="stretch", hide_index=True, height=350)

    with col_e:
        with st.container(border=True):
            render_section_header("Key Business Insights", "Live findings from analytics modules")
            ctx_ov = _collect_analysis_context(filtered_df)
            risks_ov = build_business_risks(ctx_ov)
            bands_ov = ctx_ov["discount_bands"]
            zero_band = bands_ov[bands_ov["discount_band"].str.startswith("0%")]
            if not zero_band.empty:
                zb = zero_band.iloc[0]
                render_insight_card(
                    "Opportunity",
                    "#0F766E",
                    "#F0FDFA",
                    f"Zero-Discount Margin: {zb['profit_margin_pct']:.1f}%",
                    f"{int(zb['line_items']):,} undiscounted rows generated ${zb['total_profit']:,.2f} "
                    f"profit with {zb['loss_rate_pct']:.1f}% loss rate.",
                )
            for _, rk in risks_ov.head(3).iterrows():
                sev = str(rk["severity"])
                t_col = ROSE if sev in {"Critical", "High"} else PURPLE
                t_bg = "#FFF1F2" if sev in {"Critical", "High"} else "#F5F3FF"
                render_insight_card(
                    f"Risk · {sev}",
                    t_col,
                    t_bg,
                    f"{rk['category']}",
                    str(rk["description"]),
                )

    if upload_info is not None:
        with st.expander("Uploaded CSV Cleaning Audit"):
            st.json(upload_info["metrics"])
            if not upload_info["audit"].empty:
                st.dataframe(upload_info["audit"].head(100), width="stretch", hide_index=True)

# ---------------------------------------------------------------------------
# Page 2: Sales & Trends
# ---------------------------------------------------------------------------
elif page == "Sales & Trends":
    yearly, quarterly, monthly = compute_time_sales_tables(filtered_df)
    disc_df, qty_df = compute_discount_quantity_impact(filtered_df)
    seg_df = _aggregate_sales_group(filtered_df, ["Segment"]).sort_values("total_sales", ascending=False)
    state_df = _aggregate_sales_group(filtered_df, ["State"]).sort_values("total_sales", ascending=False)

    with st.container(border=True):
        c_t, c_g = st.columns([3, 1.4])
        with c_t:
            render_section_header("Time-Series Performance", "Switch granularity to inspect growth and seasonality")
        with c_g:
            gran = st.segmented_control("Granularity", ["Monthly", "Quarterly", "Yearly"], default="Monthly", label_visibility="collapsed")
        if gran == "Yearly":
            t_df, x_col, g_col = yearly, "Order Year", "yoy_sales_growth_pct"
        elif gran == "Quarterly":
            t_df, x_col, g_col = quarterly, "Year-Quarter", "qoq_sales_growth_pct"
        else:
            t_df, x_col, g_col = monthly, "Year-Month", "mom_sales_growth_pct"

        c1, c2 = st.columns(2)
        with c1:
            fig_s = go.Figure()
            fig_s.add_bar(x=t_df[x_col].astype(str), y=t_df["total_sales"], name="Sales", marker_color=BLUE)
            fig_s.add_bar(x=t_df[x_col].astype(str), y=t_df["total_profit"], name="Profit", marker_color=TEAL)
            fig_s.update_layout(barmode="group")
            st.plotly_chart(apply_chart_theme(fig_s, f"{gran} Sales & Profit", 340, yaxis_title="USD"), width="stretch")
        with c2:
            g_vals = t_df[g_col].fillna(0.0)
            fig_g = go.Figure(
                go.Bar(
                    x=t_df[x_col].astype(str),
                    y=g_vals,
                    marker_color=[TEAL if v >= 0 else ROSE for v in g_vals],
                    name="Growth %",
                )
            )
            fig_g.add_hline(y=0, line_color="#CBD5E1", line_width=1)
            st.plotly_chart(apply_chart_theme(fig_g, f"{gran} Sales Growth (%)", 340, show_legend=False, yaxis_title="Growth (%)"), width="stretch")

    c3, c4 = st.columns(2)
    with c3:
        with st.container(border=True):
            render_section_header("Discount Tier Impact", "Profit margin (%) across applied discount rates")
            fig_d = go.Figure(
                go.Bar(
                    x=[f"{d:.0%}" for d in disc_df["Discount"]],
                    y=disc_df["profit_margin_pct"],
                    marker_color=[ROSE if v < 0 else TEAL for v in disc_df["profit_margin_pct"]],
                    text=[f"{v:.1f}%" for v in disc_df["profit_margin_pct"]],
                    textposition="outside",
                )
            )
            fig_d.add_hline(y=0, line_color="#CBD5E1", line_width=1)
            st.plotly_chart(apply_chart_theme(fig_d, height=330, show_legend=False, xaxis_title="Discount", yaxis_title="Margin (%)"), width="stretch")
    with c4:
        with st.container(border=True):
            render_section_header("Segment Sales Share", "Distribution of revenue across customer segments")
            fig_seg = px.pie(
                seg_df, names="Segment", values="total_sales", hole=0.52,
                color_discrete_sequence=[BLUE, TEAL, PURPLE],
            )
            st.plotly_chart(apply_chart_theme(fig_seg, height=330), width="stretch")

    c5, c6 = st.columns(2)
    with c5:
        with st.container(border=True):
            render_section_header("Quantity vs. Average Profit", "Mean line-item profit by units ordered")
            fig_q = px.line(qty_df, x="Quantity", y="avg_profit", markers=True, color_discrete_sequence=[PURPLE])
            fig_q.add_hline(y=0, line_dash="dash", line_color=ROSE)
            st.plotly_chart(apply_chart_theme(fig_q, height=310, show_legend=False, yaxis_title="Avg Profit (USD)"), width="stretch")
    with c6:
        with st.container(border=True):
            render_section_header("Top 10 States by Sales", "Revenue ranked across states")
            top_st = state_df.head(10).sort_values("total_sales")
            fig_st = px.bar(top_st, x="total_sales", y="State", orientation="h", color_discrete_sequence=[BLUE])
            st.plotly_chart(apply_chart_theme(fig_st, height=310, show_legend=False, xaxis_title="Sales (USD)"), width="stretch")

# ---------------------------------------------------------------------------
# Page 3: Product Performance
# ---------------------------------------------------------------------------
elif page == "Product Performance":
    cat_df, sub_df = compute_category_subcategory_performance(filtered_df)
    prod_df = compute_product_performance(filtered_df)
    rankings = compute_product_rankings(prod_df)
    amb_df = compute_product_id_name_ambiguities(filtered_df)

    st.markdown(
        f"<div class='sv-note'><strong>Data Integrity:</strong> Products are grouped by "
        f"<code>(Product ID, Product Name, Category, Sub-Category)</code> ({len(prod_df):,} pairs) "
        f"to prevent merging colliding SKUs. Ambiguities in current view: <strong>{len(amb_df)}</strong>.</div>",
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            render_section_header("Sub-Category Net Profit", "Profitable vs. loss-making sub-categories")
            sub_s = sub_df.sort_values("total_profit")
            fig_sub = go.Figure(
                go.Bar(
                    x=sub_s["total_profit"], y=sub_s["Sub-Category"], orientation="h",
                    marker_color=[ROSE if v < 0 else TEAL for v in sub_s["total_profit"]],
                )
            )
            fig_sub.add_vline(x=0, line_color="#CBD5E1", line_width=1)
            st.plotly_chart(apply_chart_theme(fig_sub, height=390, show_legend=False, xaxis_title="Profit (USD)"), width="stretch")
    with c2:
        with st.container(border=True):
            render_section_header("Discount vs. Profit Margin", "Sub-categories sized by total sales")
            fig_sc = px.scatter(
                sub_df, x="avg_discount_pct", y="profit_margin_pct",
                size="total_sales", color="Category", text="Sub-Category",
                color_discrete_sequence=[BLUE, TEAL, PURPLE],
                labels={"avg_discount_pct": "Avg Discount (%)", "profit_margin_pct": "Margin (%)"},
            )
            fig_sc.add_hline(y=0, line_dash="dash", line_color=ROSE)
            fig_sc.update_traces(textposition="top center")
            st.plotly_chart(apply_chart_theme(fig_sc, height=390), width="stretch")

    with st.container(border=True):
        rh_l, rh_r = st.columns([3, 1.2])
        with rh_l:
            render_section_header("Top & Bottom 10 Products", "Switch between Sales and Profit rankings")
        with rh_r:
            metric_choice = st.radio("Rank Products By", ["Sales", "Profit"], horizontal=True, label_visibility="collapsed")
        col_key = "total_sales" if metric_choice == "Sales" else "total_profit"
        top_df = rankings["top_10_sales" if metric_choice == "Sales" else "top_10_profit"].copy().sort_values(col_key)
        bot_df = rankings["bottom_10_sales" if metric_choice == "Sales" else "bottom_10_profit"].copy().sort_values(col_key, ascending=False)
        top_df["Label"] = top_df["Product Name"].astype(str).str.slice(0, 38) + " (" + top_df["Product ID"].astype(str).str[-4:] + ")"
        bot_df["Label"] = bot_df["Product Name"].astype(str).str.slice(0, 38) + " (" + bot_df["Product ID"].astype(str).str[-4:] + ")"

        l, r = st.columns(2)
        with l:
            fig_top = px.bar(top_df, x=col_key, y="Label", orientation="h", color_discrete_sequence=[TEAL if metric_choice == "Profit" else BLUE])
            st.plotly_chart(apply_chart_theme(fig_top, f"Top 10 by {metric_choice}", 360, show_legend=False), width="stretch")
        with r:
            fig_bot = px.bar(bot_df, x=col_key, y="Label", orientation="h", color_discrete_sequence=[ROSE if metric_choice == "Profit" else AMBER])
            st.plotly_chart(apply_chart_theme(fig_bot, f"Bottom 10 by {metric_choice}", 360, show_legend=False), width="stretch")

    with st.expander(f"Loss-Making Products ({len(rankings['loss_making']):,}) & High-Sales / Low-Profit SKUs ({len(rankings['high_sales_low_profit']):,})"):
        tab1, tab2 = st.tabs(["Loss-Making Products", "High-Sales / Low-Profit"])
        with tab1:
            st.dataframe(rankings["loss_making"], width="stretch", hide_index=True)
        with tab2:
            st.dataframe(rankings["high_sales_low_profit"], width="stretch", hide_index=True)

# ---------------------------------------------------------------------------
# Page 4: Customer & RFM
# ---------------------------------------------------------------------------
elif page == "Customer & RFM":
    cust_df = compute_customer_metrics(filtered_df)
    rfm_df, rfm_summary, snapshot_dt = compute_rfm_segmentation(filtered_df)
    loss_summary = compute_customer_loss_transactions(filtered_df)
    repeat_pct = (cust_df["is_repeat_customer"].sum() / len(cust_df) * 100.0) if len(cust_df) else 0.0

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Unique Customers", f"{len(cust_df):,}", "users", BLUE, "#EFF6FF", f"Snapshot {snapshot_dt.date()}")
    with c2:
        render_kpi_card("Repeat Rate", f"{repeat_pct:.1f}%", "repeat", TEAL, "#F0FDFA", f"{int(cust_df['is_repeat_customer'].sum()):,} repeat buyers")
    with c3:
        render_kpi_card("Avg Orders / Cust", f"{cust_df['orders'].mean():.2f}", "orders", PURPLE, "#F5F3FF", "Distinct orders")
    with c4:
        render_kpi_card("Avg Lifetime Rev", f"${cust_df['total_sales'].mean():,.2f}", "sales", BLUE, "#EFF6FF", f"{len(loss_summary):,} w/ loss orders")

    st.write("")
    st.markdown(
        "<div class='sv-note'><strong>Leakage Safeguard:</strong> Full-period RFM scores are strictly "
        "<em>descriptive analytics</em> up to the snapshot date and must not be used as order-time ML predictors.</div>",
        unsafe_allow_html=True,
    )

    l, r = st.columns(2)
    with l:
        with st.container(border=True):
            render_section_header("Revenue by RFM Segment", "Highlighted in red: At Risk customer cohorts")
            rfm_s = rfm_summary.sort_values("total_sales")
            fig_rs = go.Figure(
                go.Bar(
                    x=rfm_s["total_sales"], y=rfm_s["rfm_segment"], orientation="h",
                    marker_color=[ROSE if str(s).startswith("At Risk") else BLUE for s in rfm_s["rfm_segment"]],
                    text=[f"{p:.1f}%" for p in rfm_s["sales_share_pct"]],
                    textposition="outside",
                )
            )
            st.plotly_chart(apply_chart_theme(fig_rs, height=350, show_legend=False, xaxis_title="Sales (USD)"), width="stretch")
    with r:
        with st.container(border=True):
            render_section_header("RFM Spend Heatmap", "Average monetary spend ($) by Recency & Frequency score")
            pivot = rfm_df.pivot_table(index="r_score", columns="f_score", values="monetary", aggfunc="mean").sort_index(ascending=False)
            fig_hm = px.imshow(
                pivot, text_auto=",.0f", color_continuous_scale="Blues",
                labels={"x": "Frequency Score", "y": "Recency Score", "color": "Avg Sales"},
            )
            st.plotly_chart(apply_chart_theme(fig_hm, height=350), width="stretch")

    c5, c6 = st.columns(2)
    with c5:
        with st.container(border=True):
            render_section_header("Order Frequency Distribution", "Number of customers by distinct orders")
            freq = cust_df["orders"].value_counts().sort_index().reset_index()
            freq.columns = ["orders", "customers"]
            fig_f = px.bar(freq, x="orders", y="customers", color_discrete_sequence=[PURPLE])
            st.plotly_chart(apply_chart_theme(fig_f, height=300, show_legend=False), width="stretch")
    with c6:
        with st.container(border=True):
            render_section_header("Top 10 Customers by Sales", "Highest-revenue customer accounts")
            top_c = cust_df.nlargest(10, "total_sales").sort_values("total_sales")
            fig_tc = px.bar(top_c, x="total_sales", y="Customer Name", orientation="h", color_discrete_sequence=[TEAL])
            st.plotly_chart(apply_chart_theme(fig_tc, height=300, show_legend=False), width="stretch")

    with st.expander("RFM Segment Summary Table"):
        st.dataframe(rfm_summary, width="stretch", hide_index=True)

# ---------------------------------------------------------------------------
# Page 5: City & Regional
# ---------------------------------------------------------------------------
elif page == "City & Regional":
    city_df = compute_city_performance(filtered_df)
    state_df = compute_state_region_comparison(filtered_df)
    collisions = compute_homonymous_city_collisions(filtered_df)
    loss_cities = city_df[city_df["total_profit"] < -1e-6].sort_values("total_profit")

    st.markdown(
        f"<div class='sv-note'><strong>Geographic Key Policy:</strong> Keyed strictly on "
        f"<code>(City, State, Region)</code> ({len(city_df):,} unique markets; "
        f"<strong>{len(collisions)}</strong> homonymous city names span multiple states). "
        f"No fabricated map coordinates are generated.</div>",
        unsafe_allow_html=True,
    )

    l, r = st.columns(2)
    with l:
        with st.container(border=True):
            render_section_header("Top 10 Cities by Sales", "Revenue ranked by (City, State)")
            top_c = city_df.nlargest(10, "total_sales").sort_values("total_sales")
            fig_c1 = px.bar(top_c, x="total_sales", y="city_state", orientation="h", color_discrete_sequence=[BLUE])
            st.plotly_chart(apply_chart_theme(fig_c1, height=360, show_legend=False, xaxis_title="Sales (USD)"), width="stretch")
    with r:
        with st.container(border=True):
            render_section_header("Bottom 10 Cities by Profit", "Largest net losses by (City, State)")
            bot_c = city_df.nsmallest(10, "total_profit").sort_values("total_profit", ascending=False)
            fig_c2 = go.Figure(
                go.Bar(
                    x=bot_c["total_profit"], y=bot_c["city_state"], orientation="h",
                    marker_color=[ROSE if v < 0 else TEAL for v in bot_c["total_profit"]],
                )
            )
            fig_c2.add_vline(x=0, line_color="#CBD5E1", line_width=1)
            st.plotly_chart(apply_chart_theme(fig_c2, height=360, show_legend=False, xaxis_title="Profit (USD)"), width="stretch")

    with st.container(border=True):
        render_section_header("City Sales vs. Profit Margin (%)", "Top 100 cities by sales, sized by order count")
        top_100 = city_df.nlargest(min(100, len(city_df)), "total_sales")
        fig_cm = px.scatter(
            top_100, x="total_sales", y="profit_margin_pct", size="orders",
            color=np.where(top_100["profit_margin_pct"] < 0, "Loss-Making", "Profitable"),
            color_discrete_map={"Loss-Making": ROSE, "Profitable": TEAL},
            hover_name="city_state",
            labels={"total_sales": "Sales (USD)", "profit_margin_pct": "Margin (%)", "color": "Status"},
        )
        fig_cm.add_hline(y=0, line_dash="dash", line_color="#94A3B8")
        st.plotly_chart(apply_chart_theme(fig_cm, height=360), width="stretch")

    with st.expander(f"Loss-Making Cities ({len(loss_cities):,}) & State/Region Table"):
        t1, t2 = st.tabs(["Loss-Making Cities", "State & Region Comparison"])
        with t1:
            st.dataframe(loss_cities, width="stretch", hide_index=True)
        with t2:
            st.dataframe(state_df, width="stretch", hide_index=True)

# ---------------------------------------------------------------------------
# Page 6: Sales Forecasting
# ---------------------------------------------------------------------------
elif page == "Sales Forecasting":
    monthly_series = build_monthly_sales_series(filtered_df)
    default_h = safe_forecast_horizon(len(monthly_series), default=12)

    if default_h is None:
        st.warning(
            f"Filtered data covers only **{len(monthly_series)}** monthly period(s). "
            "Chronological forecasting requires at least **21** months (12 lag_12 + ≥6 train + ≥3 test)."
        )
    else:
        with st.container(border=True):
            max_h = min(18, len(monthly_series) - 18)
            horizon = st.slider("Holdout Test Horizon (Months)", min_value=3, max_value=max(3, max_h), value=default_h)

        comp_df, pred_df, meta = evaluate_forecast_models(monthly_series, test_months=horizon, random_state=42)

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_kpi_card("Best Model", meta["best_model_by_rmse"].split(" (")[0], "forecast", TEAL, "#F0FDFA", meta["best_model_by_rmse"])
        with c2:
            render_kpi_card("Best RMSE", f"${meta['best_rmse_usd']:,.2f}", "profit", BLUE, "#EFF6FF", f"Test {meta['test_start']}..{meta['test_end']}")
        with c3:
            render_kpi_card("Best MAE", f"${meta['best_mae_usd']:,.2f}", "sales", PURPLE, "#F5F3FF", f"Train {meta['train_start']}..{meta['train_end']}")
        with c4:
            render_kpi_card("Train / Test", f"{meta['train_months']} / {meta['test_months']} mo", "clock", BLUE, "#EFF6FF", "Strict chronological split")

        st.write("")
        with st.container(border=True):
            render_section_header("Actual vs. Predicted Monthly Sales", "One-step-ahead holdout comparison with strictly causal lag features")
            fig_fc = go.Figure()
            fig_fc.add_trace(
                go.Scatter(x=monthly_series["year_month"], y=monthly_series["sales"], name="Actual Sales", mode="lines+markers", line=dict(color=BLUE, width=2.5))
            )
            if "pred_random_forest_lag_and_calendar" in pred_df.columns:
                fig_fc.add_trace(
                    go.Scatter(x=pred_df["year_month"], y=pred_df["pred_random_forest_lag_and_calendar"], name="Random Forest", mode="lines+markers", line=dict(color=TEAL, width=2.2, dash="dash"))
                )
            if "pred_seasonal_naive_lag_12" in pred_df.columns:
                fig_fc.add_trace(
                    go.Scatter(x=pred_df["year_month"], y=pred_df["pred_seasonal_naive_lag_12"], name="Seasonal Naive (Lag 12)", mode="lines+markers", line=dict(color=PURPLE, width=1.8, dash="dot"))
                )
            st.plotly_chart(apply_chart_theme(fig_fc, height=370, yaxis_title="Sales (USD)"), width="stretch")

        c5, c6 = st.columns([1.15, 1.0])
        with c5:
            with st.container(border=True):
                render_section_header("Forecast Error Comparison", "MAE & RMSE in USD (lower is better)")
                comp_m = comp_df.melt(id_vars="model", value_vars=["mae_usd", "rmse_usd"], var_name="Metric", value_name="USD")
                comp_m["Metric"] = comp_m["Metric"].map({"mae_usd": "MAE ($)", "rmse_usd": "RMSE ($)"})
                fig_err = px.bar(
                    comp_m, y="model", x="USD", color="Metric", barmode="group", orientation="h",
                    color_discrete_map={"MAE ($)": TEAL, "RMSE ($)": BLUE},
                )
                st.plotly_chart(apply_chart_theme(fig_err, height=320), width="stretch")
        with c6:
            with st.container(border=True):
                render_section_header("Model Comparison Table", "Metrics evaluated on identical holdout period")
                st.dataframe(comp_df, width="stretch", hide_index=True, height=280)

        with st.expander("Holdout Actual vs. Predicted Table"):
            st.dataframe(pred_df.drop(columns=["month_start"], errors="ignore"), width="stretch", hide_index=True)

# ---------------------------------------------------------------------------
# Page 7: Insights & Reports
# ---------------------------------------------------------------------------
elif page == "Insights & Reports":
    ctx = _collect_analysis_context(filtered_df)
    bi_kpis = build_kpi_summary(ctx)
    risks_df = build_business_risks(ctx)
    recs_df = build_recommendations(ctx)
    bands_df = compute_discount_band_summary(filtered_df)
    report_txt = format_business_insights_report(ctx, bi_kpis, risks_df, recs_df)

    l, r = st.columns(2)
    with l:
        with st.container(border=True):
            render_section_header("Net Profit by Discount Band", "Impact of discounting intensity on net profit")
            fig_b1 = go.Figure(
                go.Bar(
                    x=bands_df["discount_band"], y=bands_df["total_profit"],
                    marker_color=[ROSE if v < 0 else TEAL for v in bands_df["total_profit"]],
                    text=[f"${v:,.0f}" for v in bands_df["total_profit"]],
                    textposition="outside",
                )
            )
            fig_b1.add_hline(y=0, line_color="#CBD5E1", line_width=1)
            st.plotly_chart(apply_chart_theme(fig_b1, height=320, show_legend=False, yaxis_title="Profit (USD)"), width="stretch")
    with r:
        with st.container(border=True):
            render_section_header("Loss-Making Rate by Discount Band", "Share of line items yielding negative profit")
            fig_b2 = px.bar(
                bands_df, x="discount_band", y="loss_rate_pct",
                color_discrete_sequence=[PURPLE], text_auto=".1f",
                labels={"loss_rate_pct": "Loss Rate (%)"},
            )
            fig_b2.update_layout(yaxis_range=[0, 114])
            st.plotly_chart(apply_chart_theme(fig_b2, height=320, show_legend=False), width="stretch")

    with st.container(border=True):
        t1, t2, t3 = st.tabs(["Business Risks", "Recommendations", "Loss-Making Products"])
        with t1:
            st.dataframe(risks_df, width="stretch", hide_index=True)
        with t2:
            st.dataframe(recs_df, width="stretch", hide_index=True)
        with t3:
            st.dataframe(ctx["product_rankings"]["loss_making"], width="stretch", hide_index=True)

    with st.container(border=True):
        render_section_header("Downloadable Reports Center", "Export filtered datasets and computed analytical reports")
        d1, d2, d3, d4 = st.columns(4)
        with d1:
            st.download_button("Business Insights (.txt)", text_to_bytes(report_txt), "business_insights_report.txt", "text/plain", width="stretch")
            st.download_button("Filtered Dataset (.csv)", df_to_csv_bytes(filtered_df), "salesvision_filtered_data.csv", "text/csv", width="stretch")
        with d2:
            st.download_button("KPI Summary (.csv)", df_to_csv_bytes(bi_kpis), "kpi_summary.csv", "text/csv", width="stretch")
            st.download_button("Business Risks (.csv)", df_to_csv_bytes(risks_df), "business_risks.csv", "text/csv", width="stretch")
        with d3:
            st.download_button("Recommendations (.csv)", df_to_csv_bytes(recs_df), "business_recommendations.csv", "text/csv", width="stretch")
            st.download_button("Product Performance (.csv)", df_to_csv_bytes(ctx["products"]), "product_performance.csv", "text/csv", width="stretch")
        with d4:
            st.download_button("RFM Segmentation (.csv)", df_to_csv_bytes(ctx["rfm"]), "rfm_segmentation.csv", "text/csv", width="stretch")
            st.download_button("City Performance (.csv)", df_to_csv_bytes(ctx["cities"]), "city_performance.csv", "text/csv", width="stretch")
