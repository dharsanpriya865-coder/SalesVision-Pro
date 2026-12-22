"""Reusable Business Intelligence UI design system for SalesVision Pro.

Provides clean, minimal, executive styling and pure-UI helper components.
No business analytics logic is duplicated here: period-over-period KPI trends
delegate strictly to ``src.sales_analysis.compute_time_sales_tables``.
"""

from __future__ import annotations

import html
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.sales_analysis import compute_time_sales_tables

# ---------------------------------------------------------------------------
# Design Tokens
# ---------------------------------------------------------------------------
NAVY = "#0F1F3D"
NAVY_SOFT = "#192D52"
BLUE = "#2563EB"
TEAL = "#0D9488"
PURPLE = "#6D28D9"
AMBER = "#D97706"
ROSE = "#E11D48"
SLATE = "#64748B"
TEXT = "#0F172A"
TEXT_MUTED = "#475569"
BG_CANVAS = "#F4F7FB"
CARD_BG = "#FFFFFF"
BORDER = "#E2E8F0"

# Crisp minimalist inline SVG icons (18x18 stroke icons)
ICONS: dict[str, str] = {
    "sales": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="12" y1="1" x2="12" y2="23"/>'
        '<path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg>'
    ),
    "profit": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/>'
        '<polyline points="17 6 23 6 23 12"/></svg>'
    ),
    "orders": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M6 2L3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"/>'
        '<line x1="3" y1="6" x2="21" y2="6"/>'
        '<path d="M16 10a4 4 0 0 1-8 0"/></svg>'
    ),
    "margin": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="19" y1="5" x2="5" y2="19"/>'
        '<circle cx="6.5" cy="6.5" r="2.5"/><circle cx="17.5" cy="17.5" r="2.5"/></svg>'
    ),
    "users": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/>'
        '<circle cx="9" cy="7" r="4"/>'
        '<path d="M23 21v-2a4 4 0 0 0-3-3.87"/>'
        '<path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>'
    ),
    "repeat": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="17 1 21 5 17 9"/>'
        '<path d="M3 11V9a4 4 0 0 1 4-4h14"/>'
        '<polyline points="7 23 3 19 7 15"/>'
        '<path d="M21 13v2a4 4 0 0 1-4 4H3"/></svg>'
    ),
    "forecast": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M3 3v18h18"/>'
        '<path d="M7 14l4-4 3 3 5-6"/></svg>'
    ),
    "clock": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>'
    ),
}


def inject_global_css() -> None:
    """Inject clean, modern Business Intelligence CSS (Inter, navy sidebar, white cards)."""
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        html, body, [class*="css"] {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            color: {TEXT};
        }}

        /* Light blue-white main canvas */
        .stApp, [data-testid="stAppViewContainer"] {{
            background-color: {BG_CANVAS};
        }}
        .block-container {{
            padding-top: 1.25rem;
            padding-bottom: 2.25rem;
            max-width: 1440px;
        }}
        header[data-testid="stHeader"] {{
            background-color: {BG_CANVAS};
        }}

        /* Dark navy sidebar */
        section[data-testid="stSidebar"] {{
            background-color: {NAVY};
            border-right: 1px solid #0B1730;
        }}
        section[data-testid="stSidebar"] * {{
            color: #E2E8F0;
        }}
        section[data-testid="stSidebar"] hr {{
            border-color: rgba(255, 255, 255, 0.12);
            margin: 0.9rem 0;
        }}
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] .stCaption {{
            color: #94A3B8 !important;
            font-size: 0.80rem !important;
            font-weight: 500;
        }}
        section[data-testid="stSidebar"] div[role="radiogroup"] > label {{
            background: transparent;
            border-radius: 8px;
            padding: 0.48rem 0.65rem !important;
            margin-bottom: 0.18rem;
            transition: background-color 0.15s ease;
            border: 1px solid transparent;
        }}
        section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {{
            background: rgba(255, 255, 255, 0.08);
        }}
        section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {{
            background: {BLUE};
            border-color: rgba(255, 255, 255, 0.16);
        }}
        section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) p {{
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }}
        section[data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-child {{
            display: none;
        }}
        section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] {{
            background-color: {NAVY_SOFT};
            border: 1px dashed rgba(148, 163, 184, 0.55);
            border-radius: 10px;
        }}
        section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button {{
            background-color: #FFFFFF;
            color: {NAVY} !important;
            border: none;
            font-weight: 600;
        }}
        section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button * {{
            color: {NAVY} !important;
        }}
        section[data-testid="stSidebar"] [data-baseweb="select"] > div,
        section[data-testid="stSidebar"] [data-baseweb="input"] > div {{
            background-color: {NAVY_SOFT};
            border-color: rgba(148, 163, 184, 0.30);
            border-radius: 8px;
        }}
        section[data-testid="stSidebar"] [data-baseweb="tag"] {{
            background-color: rgba(37, 99, 235, 0.35);
        }}

        /* Sidebar brand & footer */
        .sv-brand {{
            display: flex;
            align-items: center;
            gap: 0.7rem;
            padding: 0.25rem 0.15rem 0.5rem 0.15rem;
        }}
        .sv-logo {{
            width: 36px;
            height: 36px;
            border-radius: 9px;
            background: {BLUE};
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
            color: #FFFFFF;
            font-weight: 700;
            font-size: 0.95rem;
            letter-spacing: -0.03em;
        }}
        .sv-brand-title {{
            font-size: 1.08rem;
            font-weight: 700;
            color: #FFFFFF !important;
            line-height: 1.15;
            letter-spacing: -0.02em;
        }}
        .sv-brand-sub {{
            font-size: 0.70rem;
            color: #94A3B8 !important;
            margin-top: 2px;
        }}
        .sv-nav-label {{
            font-size: 0.68rem;
            font-weight: 600;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: #94A3B8 !important;
            margin: 0.35rem 0 0.35rem 0.25rem;
        }}
        .sv-sidebar-footer {{
            border-top: 1px solid rgba(255, 255, 255, 0.12);
            margin-top: 1.1rem;
            padding-top: 0.75rem;
            font-size: 0.72rem;
            color: #94A3B8 !important;
            line-height: 1.45;
        }}

        /* Top Executive Header Card */
        .sv-header {{
            background: {CARD_BG};
            border: 1px solid {BORDER};
            border-radius: 12px;
            padding: 1.1rem 1.4rem;
            margin-bottom: 1.1rem;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 0.75rem;
        }}
        .sv-header-title {{
            font-size: 1.40rem;
            font-weight: 700;
            color: {TEXT};
            letter-spacing: -0.02em;
            margin: 0;
            line-height: 1.2;
        }}
        .sv-header-sub {{
            font-size: 0.86rem;
            color: {TEXT_MUTED};
            margin: 0.22rem 0 0 0;
        }}
        .sv-header-meta {{
            display: flex;
            align-items: center;
            gap: 0.5rem;
            flex-wrap: wrap;
        }}
        .sv-pill {{
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            padding: 0.30rem 0.70rem;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 600;
            border: 1px solid {BORDER};
            background: #F8FAFC;
            color: {TEXT_MUTED};
        }}
        .sv-pill-live {{
            background: #F0FDFA;
            border-color: #99F6E4;
            color: #0F766E;
        }}
        .sv-pill-demo {{
            background: #FFFBEB;
            border-color: #FDE68A;
            color: #B45309;
        }}
        .sv-dot {{
            width: 7px;
            height: 7px;
            border-radius: 50%;
            display: inline-block;
        }}

        /* KPI Cards */
        .sv-kpi {{
            background: {CARD_BG};
            border: 1px solid {BORDER};
            border-radius: 12px;
            padding: 1.0rem 1.15rem;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
            height: 100%;
        }}
        .sv-kpi-top {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.55rem;
        }}
        .sv-kpi-label {{
            font-size: 0.78rem;
            font-weight: 600;
            color: {SLATE};
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }}
        .sv-kpi-icon {{
            width: 34px;
            height: 34px;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
        }}
        .sv-kpi-value {{
            font-size: 1.60rem;
            font-weight: 700;
            color: {TEXT};
            letter-spacing: -0.025em;
            font-variant-numeric: tabular-nums;
            line-height: 1.15;
        }}
        .sv-kpi-bottom {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 0.4rem;
            margin-top: 0.48rem;
            flex-wrap: wrap;
        }}
        .sv-kpi-sub {{
            font-size: 0.76rem;
            color: {SLATE};
        }}
        .sv-trend {{
            font-size: 0.72rem;
            font-weight: 600;
            padding: 0.12rem 0.46rem;
            border-radius: 999px;
            white-space: nowrap;
        }}
        .sv-trend-up {{ background: #ECFDF5; color: #047857; }}
        .sv-trend-down {{ background: #FFF1F2; color: #BE123C; }}

        /* Section headers & clean white containers */
        .sv-section-title {{
            font-size: 1.00rem;
            font-weight: 700;
            color: {TEXT};
            letter-spacing: -0.01em;
            margin: 0.1rem 0 0.15rem 0;
        }}
        .sv-section-sub {{
            font-size: 0.80rem;
            color: {SLATE};
            margin: 0 0 0.65rem 0;
        }}
        .sv-note {{
            background: {CARD_BG};
            border: 1px solid {BORDER};
            border-left: 3px solid {BLUE};
            border-radius: 8px;
            padding: 0.65rem 0.95rem;
            font-size: 0.84rem;
            color: {TEXT_MUTED};
            margin-bottom: 0.9rem;
        }}
        .sv-insight {{
            background: {CARD_BG};
            border: 1px solid {BORDER};
            border-radius: 10px;
            padding: 0.80rem 0.95rem;
            margin-bottom: 0.55rem;
        }}
        .sv-insight-tag {{
            display: inline-block;
            font-size: 0.68rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            padding: 0.12rem 0.45rem;
            border-radius: 4px;
            margin-bottom: 0.30rem;
        }}
        .sv-insight-title {{
            font-size: 0.88rem;
            font-weight: 600;
            color: {TEXT};
            margin: 0 0 0.15rem 0;
        }}
        .sv-insight-detail {{
            font-size: 0.80rem;
            color: {TEXT_MUTED};
            margin: 0;
            line-height: 1.42;
        }}

        /* Streamlit native bordered containers styled as crisp BI cards */
        div[data-testid="stVerticalBlockBorderWrapper"] {{
            background: {CARD_BG};
            border: 1px solid {BORDER} !important;
            border-radius: 12px !important;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        }}

        /* Download & standard buttons */
        .stDownloadButton > button {{
            border-radius: 8px;
            border: 1px solid {BORDER};
            background: {CARD_BG};
            color: {TEXT};
            font-weight: 500;
            font-size: 0.84rem;
        }}
        .stDownloadButton > button:hover {{
            border-color: {BLUE};
            color: {BLUE};
            background: #EFF6FF;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_brand() -> None:
    """Render the clean SalesVision Pro logo & subtitle inside the navy sidebar."""
    st.markdown(
        """
        <div class="sv-brand">
            <div class="sv-logo">SV</div>
            <div>
                <div class="sv-brand-title">SalesVision Pro</div>
                <div class="sv-brand-sub">Retail Intelligence &amp; Predictive Analytics</div>
            </div>
        </div>
        <div class="sv-nav-label">Workspace</div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_footer() -> None:
    """Render subtle footer branding at the bottom of the sidebar."""
    st.markdown(
        """
        <div class="sv-sidebar-footer">
            <strong>SalesVision Pro</strong> &bull; BI Suite<br/>
            Powered by Python, Pandas, Scikit-learn &amp; Plotly
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_header(
    page_title: str,
    subtitle: str,
    data_label: str,
    row_count: int,
    is_demo: bool,
) -> None:
    """Render the crisp white top header with Live/Demo status and dataset info."""
    pill_cls = "sv-pill sv-pill-demo" if is_demo else "sv-pill sv-pill-live"
    dot_color = AMBER if is_demo else TEAL
    mode_text = "Demo Mode" if is_demo else "Live Data"
    safe_title = html.escape(page_title)
    safe_subtitle = html.escape(subtitle)
    safe_label = html.escape(data_label)
    st.markdown(
        f"""
        <div class="sv-header">
            <div>
                <div class="sv-header-title">SalesVision Pro &mdash; {safe_title}</div>
                <div class="sv-header-sub">{safe_subtitle}</div>
            </div>
            <div class="sv-header-meta">
                <span class="{pill_cls}">
                    <span class="sv-dot" style="background:{dot_color};"></span>
                    {mode_text}
                </span>
                <span class="sv-pill">{row_count:,} records</span>
                <span class="sv-pill">{safe_label}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    title: str,
    value: str,
    icon_name: str,
    accent_color: str,
    icon_bg: str,
    subtitle: str = "",
    trend_text: str | None = None,
    trend_positive: bool | None = None,
) -> None:
    """Render a minimal rounded white KPI card with optional real trend indicator."""
    icon_svg = ICONS.get(icon_name, ICONS["sales"])
    trend_html = ""
    if trend_text:
        t_cls = "sv-trend sv-trend-up" if trend_positive else "sv-trend sv-trend-down"
        arrow = "▲ " if trend_positive else "▼ "
        trend_html = f'<span class="{t_cls}">{arrow}{html.escape(trend_text)}</span>'

    safe_title = html.escape(title)
    safe_value = html.escape(value)
    safe_subtitle = html.escape(subtitle)
    st.markdown(
        f"""
        <div class="sv-kpi" style="border-top: 3px solid {accent_color};">
            <div class="sv-kpi-top">
                <span class="sv-kpi-label">{safe_title}</span>
                <span class="sv-kpi-icon" style="background:{icon_bg}; color:{accent_color};">
                    {icon_svg}
                </span>
            </div>
            <div class="sv-kpi-value">{safe_value}</div>
            <div class="sv-kpi-bottom">
                <span class="sv-kpi-sub">{safe_subtitle}</span>
                {trend_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_header(title: str, subtitle: str = "") -> None:
    """Render consistent section title and muted caption inside a card block."""
    st.markdown(f'<div class="sv-section-title">{html.escape(title)}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="sv-section-sub">{html.escape(subtitle)}</div>', unsafe_allow_html=True)


def render_insight_card(tag: str, tag_color: str, tag_bg: str, title: str, detail: str) -> None:
    """Render a crisp risk or opportunity insight card backed by real computed data."""
    st.markdown(
        f"""
        <div class="sv-insight">
            <span class="sv-insight-tag" style="color:{tag_color}; background:{tag_bg};">{html.escape(tag)}</span>
            <div class="sv-insight-title">{html.escape(title)}</div>
            <div class="sv-insight-detail">{html.escape(detail)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def apply_chart_theme(
    fig: go.Figure,
    title: str = "",
    height: int = 340,
    show_legend: bool = True,
    xaxis_title: str = "",
    yaxis_title: str = "",
) -> go.Figure:
    """Apply unified minimal BI Plotly styling matching the Inter white-card design system."""
    layout_kwargs: dict[str, Any] = dict(
        height=height,
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif", color=TEXT, size=12),
        margin=dict(l=14, r=14, t=42 if title else 22, b=18),
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            font=dict(size=11, color=TEXT_MUTED),
        ),
        xaxis=dict(
            title=xaxis_title,
            showgrid=False,
            linecolor=BORDER,
            tickfont=dict(color=SLATE, size=11),
        ),
        yaxis=dict(
            title=yaxis_title,
            showgrid=True,
            gridcolor="#EDF2F7",
            zerolinecolor=BORDER,
            tickfont=dict(color=SLATE, size=11),
        ),
        hoverlabel=dict(bgcolor=NAVY, font_size=12, font_color="#FFFFFF"),
    )
    if title:
        layout_kwargs["title"] = dict(text=title, font=dict(size=14, color=TEXT), x=0.0, xanchor="left")
    fig.update_layout(**layout_kwargs)
    return fig


def compute_yoy_kpi_deltas(df: pd.DataFrame) -> dict[str, tuple[str, bool] | None]:
    """Compute genuine latest-year vs. prior-consecutive-year KPI deltas.

    Returns ``None`` for every metric if fewer than two consecutive years exist
    or when the prior-year denominator is zero (never fabricates growth figures).
    """
    empty: dict[str, tuple[str, bool] | None] = {
        "sales": None,
        "profit": None,
        "orders": None,
        "margin": None,
    }
    if df.empty or "Order Date" not in df.columns:
        return empty

    yearly, _, _ = compute_time_sales_tables(df)
    if len(yearly) < 2:
        return empty

    yearly = yearly.sort_values("Order Year").reset_index(drop=True)
    curr = yearly.iloc[-1]
    prev = yearly.iloc[-2]
    if int(curr["Order Year"]) - int(prev["Order Year"]) != 1:
        return empty

    prev_yr = int(prev["Order Year"])

    def _pct(c_val: float, p_val: float) -> tuple[str, bool] | None:
        if pd.isna(c_val) or pd.isna(p_val) or p_val == 0:
            return None
        delta = ((float(c_val) - float(p_val)) / abs(float(p_val))) * 100.0
        return f"{delta:+.1f}% vs {prev_yr}", bool(delta >= 0)

    margin_diff = float(curr["profit_margin_pct"]) - float(prev["profit_margin_pct"])
    margin_tuple = (
        (f"{margin_diff:+.1f} pp vs {prev_yr}", bool(margin_diff >= 0))
        if pd.notna(margin_diff)
        else None
    )

    return {
        "sales": _pct(curr["total_sales"], prev["total_sales"]),
        "profit": _pct(curr["total_profit"], prev["total_profit"]),
        "orders": _pct(curr["orders"], prev["orders"]),
        "margin": margin_tuple,
    }
