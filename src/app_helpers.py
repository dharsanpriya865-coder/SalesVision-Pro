"""Reusable, UI-independent data and validation helpers for the Streamlit app.

All analytics, cleaning, KPI, RFM, forecasting, and insight calculations delegate
directly to existing verified ``src/`` modules to avoid duplicating business logic.
"""

from __future__ import annotations

import io
from datetime import date
from pathlib import Path
from typing import Any, Sequence

import numpy as np
import pandas as pd

from src.analysis_utils import load_analysis_data
from src.data_cleaning import DEFAULT_CLEANED_DATA_PATH, clean_sales_data
from src.data_loader import (
    DEFAULT_ENCODING,
    DEFAULT_RAW_DATA_PATH,
    REQUIRED_COLUMNS,
    load_superstore_data,
    validate_required_columns,
)
from src.sales_analysis import compute_sales_kpis

UPLOAD_ENCODINGS: tuple[str, ...] = ("utf-8-sig", "utf-8", "cp1252", "latin1")


DEMO_DATASET_LABEL = "Synthetic Demo Dataset (no restricted CSV bundled)"


def generate_demo_dataset(seed: int = 42, months: int = 48) -> pd.DataFrame:
    """Generate a deterministic, schema-compatible synthetic demo dataset in memory.

    Used ONLY when local Superstore CSVs are unavailable (e.g., Streamlit Community
    Cloud) so all 7 dashboard pages work without redistributing restricted data.
    Uses clearly distinct dates (2021-2024) and synthetic IDs so it can never be
    mistaken for the real Sample Superstore dataset.
    """
    rng = np.random.default_rng(seed)
    start_month = pd.Timestamp("2021-01-01")
    categories = {
        "Technology": [("Phones", 320.0), ("Accessories", 85.0), ("Copiers", 900.0)],
        "Furniture": [("Chairs", 240.0), ("Tables", 420.0), ("Bookcases", 190.0)],
        "Office Supplies": [("Paper", 32.0), ("Binders", 45.0), ("Storage", 110.0)],
    }
    geo_options = [
        ("Demo Harbor", "State A", "West", "02110"),
        ("Sample Creek", "State B", "West", "94105"),
        ("Testville", "State C", "East", "10001"),
        ("Northbridge", "State D", "East", "19104"),
        ("Clearwater Demo", "State E", "Central", "60601"),
        ("Pinecrest Sample", "State F", "Central", "77002"),
        ("Oakridge Demo", "State G", "South", "30303"),
        ("Riverbend Demo", "State H", "South", "33101"),
    ]
    segments = ["Consumer", "Corporate", "Home Office"]
    ship_modes = ["Standard Class", "Second Class", "First Class", "Same Day"]
    discount_tiers = [0.0, 0.0, 0.0, 0.1, 0.2, 0.2, 0.3, 0.4, 0.5]

    rows: list[dict[str, Any]] = []
    row_id = 1
    cat_keys = list(categories.keys())
    for m_idx in range(months):
        month_dt = start_month + pd.DateOffset(months=m_idx)
        n_orders = int(rng.integers(8, 13))
        seasonal = 1.0 + 0.35 * np.sin(2.0 * np.pi * (month_dt.month - 3) / 12.0)
        for o_idx in range(n_orders):
            order_id = f"DM-{month_dt.year}-{m_idx:02d}{o_idx:03d}"
            order_date = month_dt + pd.Timedelta(days=int(rng.integers(0, 27)))
            ship_date = order_date + pd.Timedelta(days=int(rng.integers(1, 7)))
            cust_num = int(rng.integers(1, 31))
            city, state, region, postal = geo_options[int(rng.integers(0, len(geo_options)))]
            segment = segments[int(rng.integers(0, len(segments)))]
            ship_mode = ship_modes[int(rng.integers(0, len(ship_modes)))]
            n_items = int(rng.integers(1, 3))
            for item_idx in range(n_items):
                cat = cat_keys[int(rng.integers(0, len(cat_keys)))]
                sub_cat, base_price = categories[cat][int(rng.integers(0, len(categories[cat])))]
                prod_num = int(rng.integers(1, 6))
                qty = int(rng.integers(1, 7))
                discount = float(discount_tiers[int(rng.integers(0, len(discount_tiers)))])
                gross = base_price * qty * seasonal * float(rng.uniform(0.8, 1.25))
                sales = round(gross * (1.0 - discount), 2)
                margin_base = 0.28 if sub_cat != "Tables" else 0.14
                profit = round(sales * (margin_base - 0.85 * discount), 2)
                rows.append(
                    {
                        "Row ID": row_id,
                        "Order ID": order_id,
                        "Order Date": order_date,
                        "Ship Date": ship_date,
                        "Ship Mode": ship_mode,
                        "Customer ID": f"DC-{cust_num:03d}",
                        "Customer Name": f"Demo Customer {cust_num:02d}",
                        "Segment": segment,
                        "Country": "United States",
                        "City": city,
                        "State": state,
                        "Postal Code": postal,
                        "Region": region,
                        "Product ID": f"DM-{sub_cat[:3].upper()}-{prod_num:03d}",
                        "Category": cat,
                        "Sub-Category": sub_cat,
                        "Product Name": f"Demo {sub_cat} Model {prod_num}",
                        "Sales": sales,
                        "Quantity": qty,
                        "Discount": discount,
                        "Profit": profit,
                    }
                )
                row_id += 1

    return pd.DataFrame(rows)


def load_default_dataset(
    cleaned_path: str | Path = DEFAULT_CLEANED_DATA_PATH,
    raw_path: str | Path = DEFAULT_RAW_DATA_PATH,
    allow_demo_fallback: bool = True,
) -> tuple[pd.DataFrame, str]:
    """Load the local cleaned dataset, raw CSV fallback, or synthetic demo data."""
    c_path = Path(cleaned_path)
    if c_path.exists():
        df = load_analysis_data(c_path)
        return df, "Sample Superstore (pre-cleaned local dataset)"

    r_path = Path(raw_path)
    if r_path.exists():
        raw_df = load_superstore_data(r_path, encoding=DEFAULT_ENCODING)
        cleaned_df, _, _ = clean_sales_data(raw_df)
        return cleaned_df, "Sample Superstore (cleaned from raw CSV)"

    if allow_demo_fallback:
        return generate_demo_dataset(), DEMO_DATASET_LABEL

    raise FileNotFoundError(
        "No default dataset found. Please upload a valid sales CSV in the sidebar "
        f"or place Sample_Superstore.csv in {r_path}."
    )


def validate_and_clean_uploaded_csv(
    file_bytes: bytes,
    filename: str = "uploaded.csv",
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any], str]:
    """Decode, validate, and clean an uploaded sales CSV without touching disk.

    Raises ``ValueError`` with a user-friendly message when the file is empty,
    undecodable, malformed, missing required columns, or yields zero valid rows.
    """
    if not file_bytes or len(file_bytes) == 0:
        raise ValueError(f"Uploaded file '{filename}' is empty (0 bytes).")

    raw_df: pd.DataFrame | None = None
    encoding_used: str | None = None
    last_error: Exception | None = None

    for enc in UPLOAD_ENCODINGS:
        try:
            raw_df = pd.read_csv(io.BytesIO(file_bytes), encoding=enc)
            encoding_used = enc
            break
        except UnicodeDecodeError as exc:
            last_error = exc
        except pd.errors.EmptyDataError as exc:
            raise ValueError(f"Uploaded CSV '{filename}' contains no data rows.") from exc
        except pd.errors.ParserError as exc:
            raise ValueError(f"Failed to parse CSV '{filename}': {exc}") from exc

    if raw_df is None or encoding_used is None:
        raise ValueError(
            f"Unable to decode '{filename}' using supported encodings "
            f"({', '.join(UPLOAD_ENCODINGS)}): {last_error}"
        )

    if raw_df.empty:
        raise ValueError(f"Uploaded CSV '{filename}' contains headers only (0 data rows).")

    validate_required_columns(raw_df, REQUIRED_COLUMNS)
    cleaned_df, audit_df, metrics = clean_sales_data(raw_df)
    if cleaned_df.empty:
        raise ValueError(
            f"No valid records remained in '{filename}' after data cleaning validation."
        )
    return cleaned_df, audit_df, metrics, encoding_used


def filter_sales_data(
    df: pd.DataFrame,
    date_range: tuple[date, date] | None = None,
    regions: Sequence[str] | None = None,
    categories: Sequence[str] | None = None,
    segments: Sequence[str] | None = None,
) -> pd.DataFrame:
    """Apply interactive sidebar filters and return a safe filtered copy."""
    filtered = df.copy()
    if date_range is not None and len(date_range) == 2:
        start_dt = pd.Timestamp(date_range[0])
        end_dt = pd.Timestamp(date_range[1])
        filtered = filtered[
            (filtered["Order Date"] >= start_dt) & (filtered["Order Date"] <= end_dt)
        ]
    if regions is not None:
        filtered = filtered[filtered["Region"].isin(list(regions))]
    if categories is not None:
        filtered = filtered[filtered["Category"].isin(list(categories))]
    if segments is not None:
        filtered = filtered[filtered["Segment"].isin(list(segments))]
    return filtered.reset_index(drop=True)


def get_kpi_dict(df: pd.DataFrame) -> dict[str, float]:
    """Compute core KPIs by delegating directly to ``src.sales_analysis.compute_sales_kpis``."""
    kpis = compute_sales_kpis(df)
    return {str(k): float(v) for k, v in zip(kpis["metric"], kpis["value"])}


def df_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Serialize a DataFrame to UTF-8 CSV bytes for Streamlit download buttons."""
    return df.to_csv(index=False).encode("utf-8")


def text_to_bytes(text: str) -> bytes:
    """Serialize a text report to UTF-8 bytes for Streamlit download buttons."""
    return text.encode("utf-8")


def safe_forecast_horizon(month_count: int, default: int = 12) -> int | None:
    """Return a valid holdout horizon (months) or ``None`` if history is too short."""
    # Need > 12 lag initialization rows + at least 6 training rows + at least 3 test rows
    max_test = month_count - 12 - 6
    if max_test < 3:
        return None
    return min(default, max_test)
