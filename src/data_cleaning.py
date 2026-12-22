"""Phase 4: Data cleaning, validation, and record-level auditing module."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.data_loader import (
    DEFAULT_ENCODING,
    DEFAULT_RAW_DATA_PATH,
    DEFAULT_REPORTS_DIR,
    REQUIRED_COLUMNS,
    load_superstore_data,
    validate_required_columns,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CLEANED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "superstore_cleaned.csv"
DEFAULT_CLEANING_REPORT_PATH = DEFAULT_REPORTS_DIR / "data_cleaning_report.txt"
DEFAULT_CLEANING_AUDIT_PATH = DEFAULT_REPORTS_DIR / "data_cleaning_audit.csv"

DATE_COLUMNS: tuple[str, ...] = ("Order Date", "Ship Date")
CRITICAL_NON_NULL_COLUMNS: tuple[str, ...] = (
    "Order ID",
    "Order Date",
    "Customer ID",
    "Product ID",
    "Sales",
    "Quantity",
)
MULTI_SPACE_RE = re.compile(r" {2,}")
AUDIT_COLUMNS: tuple[str, ...] = (
    "row_id",
    "order_id",
    "product_id",
    "action",
    "column",
    "old_value",
    "new_value",
    "reason",
)


def _normalize_text_value(value: Any) -> Any:
    """Normalize non-breaking spaces, collapse repeated spaces, and strip edges."""
    if pd.isna(value):
        return value
    text = str(value).replace("\xa0", " ")
    text = MULTI_SPACE_RE.sub(" ", text)
    return text.strip()


def format_postal_code(value: Any) -> str | None:
    """Format a US Postal Code as a 5-digit zero-padded string.

    Returns ``None`` if the value is missing or cannot be converted to digits.
    """
    if pd.isna(value):
        return None
    raw = str(value).strip()
    if raw.endswith(".0") and raw[:-2].isdigit():
        raw = raw[:-2]
    if not raw or not raw.isdigit() or len(raw) > 5:
        return None
    return raw.zfill(5)


def _record_audit(
    audit_records: list[dict[str, Any]],
    row: pd.Series,
    action: str,
    column: str,
    old_value: Any,
    new_value: Any,
    reason: str,
) -> None:
    """Append a structured entry to the record-level audit log."""
    audit_records.append(
        {
            "row_id": row.get("Row ID"),
            "order_id": row.get("Order ID"),
            "product_id": row.get("Product ID"),
            "action": action,
            "column": column,
            "old_value": old_value,
            "new_value": new_value,
            "reason": reason,
        }
    )


def _find_remaining_quality_issues(df: pd.DataFrame) -> dict[str, Any]:
    """Identify source-data inconsistencies that are documented rather than altered."""
    issues: dict[str, Any] = {}

    if {"Product ID", "Product Name"}.issubset(df.columns):
        id_to_names = df.groupby("Product ID")["Product Name"].nunique()
        name_to_ids = df.groupby("Product Name")["Product ID"].nunique()
        issues["product_ids_with_multiple_names"] = int((id_to_names > 1).sum())
        issues["product_names_with_multiple_ids"] = int((name_to_ids > 1).sum())
    else:
        issues["product_ids_with_multiple_names"] = 0
        issues["product_names_with_multiple_ids"] = 0

    if {"Customer ID", "Customer Name"}.issubset(df.columns):
        cid_to_names = df.groupby("Customer ID")["Customer Name"].nunique()
        issues["customer_ids_with_multiple_names"] = int((cid_to_names > 1).sum())
    else:
        issues["customer_ids_with_multiple_names"] = 0

    if "Order ID" in df.columns:
        for col in ("Customer ID", "Order Date", "City"):
            if col in df.columns:
                n_bad = int((df.groupby("Order ID")[col].nunique() > 1).sum())
                issues[f"order_ids_with_multiple_{col.lower().replace(' ', '_')}"] = n_bad

    if {"Order ID", "Product ID"}.issubset(df.columns):
        dup_pairs = df[df.duplicated(subset=["Order ID", "Product ID"], keep=False)]
        issues["retained_split_order_product_pairs"] = int(
            dup_pairs.groupby(["Order ID", "Product ID"]).ngroups
        )
        issues["retained_split_order_product_rows"] = int(len(dup_pairs))
    else:
        issues["retained_split_order_product_pairs"] = 0
        issues["retained_split_order_product_rows"] = 0

    if "Profit" in df.columns:
        issues["negative_profit_rows_preserved"] = int((df["Profit"] < 0).sum())
        issues["zero_profit_rows_preserved"] = int((df["Profit"] == 0).sum())

    if "Country" in df.columns:
        issues["constant_country_only"] = bool(df["Country"].nunique(dropna=True) == 1)

    return issues


def clean_sales_data(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Clean and validate the Superstore sales DataFrame without mutating input.

    Business rules applied:
    1. Normalize non-breaking spaces (``\\xa0``), repeated spaces, and edge whitespace
       in all text columns.
    2. Format ``Postal Code`` as a 5-digit zero-padded string (preserving East Coast
       leading zeros). Flag rows with unrecoverable postal codes for review.
    3. Convert ``Order Date`` and ``Ship Date`` to ``datetime64``; drop rows with
       unparseable dates or ``Ship Date < Order Date``.
    4. Validate ``Sales > 0``, ``Quantity > 0`` (integer), ``0 <= Discount <= 1``, and
       finite ``Profit``. Negative ``Profit`` values are preserved as genuine losses.
    5. Handle missing values only where necessary (drop rows missing critical business
       keys; impute missing optional text values with ``"Unknown"`` if present).
    6. Remove exact duplicate transactions (identical across all columns excluding
       ``Row ID``), keeping the first occurrence. Retain and flag non-identical
       duplicate ``(Order ID, Product ID)`` rows representing split line items.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"df must be a pandas DataFrame, got {type(df).__name__}.")
    if df.empty:
        raise ValueError("Cannot clean an empty DataFrame.")
    validate_required_columns(df, REQUIRED_COLUMNS)

    cleaned = df.copy(deep=True)
    original_row_count = int(len(cleaned))
    audit_records: list[dict[str, Any]] = []
    modified_row_ids: set[Any] = set()
    removed_row_ids: set[Any] = set()
    flagged_row_ids: set[Any] = set()

    # Step 1: Text normalization (whitespace and non-breaking spaces)
    text_columns = [
        col
        for col in cleaned.columns
        if col not in ("Row ID", "Postal Code", "Sales", "Quantity", "Discount", "Profit")
        and col not in DATE_COLUMNS
        and pd.api.types.is_string_dtype(cleaned[col])
    ]
    text_mod_counts: dict[str, int] = {}
    for col in text_columns:
        before = cleaned[col]
        after = before.map(_normalize_text_value)
        changed_mask = before.notna() & (before.astype(str) != after.astype(str))
        changed_count = int(changed_mask.sum())
        if changed_count > 0:
            text_mod_counts[col] = changed_count
            for idx in cleaned.index[changed_mask]:
                row = cleaned.loc[idx]
                old_val = before.loc[idx]
                new_val = after.loc[idx]
                reasons = []
                if "\xa0" in str(old_val):
                    reasons.append("replaced non-breaking space")
                if MULTI_SPACE_RE.search(str(old_val).replace("\xa0", " ")):
                    reasons.append("collapsed consecutive spaces")
                if str(old_val).replace("\xa0", " ") != str(old_val).replace("\xa0", " ").strip():
                    reasons.append("trimmed leading/trailing whitespace")
                _record_audit(
                    audit_records,
                    row,
                    action="modified",
                    column=col,
                    old_value=old_val,
                    new_value=new_val,
                    reason="; ".join(reasons) or "normalized text whitespace",
                )
                modified_row_ids.add(row["Row ID"])
        cleaned[col] = after

    # Step 2: Postal Code formatting (preserve leading zeros as 5-digit strings)
    raw_postal = cleaned["Postal Code"].copy()
    formatted_postal = raw_postal.map(format_postal_code)
    postal_invalid_mask = raw_postal.notna() & formatted_postal.isna()
    for idx in cleaned.index[postal_invalid_mask]:
        row = cleaned.loc[idx]
        _record_audit(
            audit_records,
            row,
            action="flagged",
            column="Postal Code",
            old_value=raw_postal.loc[idx],
            new_value=None,
            reason="invalid postal code format (kept for review; set to missing)",
        )
        flagged_row_ids.add(row["Row ID"])

    postal_changed_mask = formatted_postal.notna() & (
        raw_postal.astype(str).str.strip() != formatted_postal.astype(str)
    )
    postal_padded_count = int(postal_changed_mask.sum())
    for idx in cleaned.index[postal_changed_mask]:
        row = cleaned.loc[idx]
        _record_audit(
            audit_records,
            row,
            action="modified",
            column="Postal Code",
            old_value=raw_postal.loc[idx],
            new_value=formatted_postal.loc[idx],
            reason="zero-padded Postal Code to 5-digit string to preserve leading zero",
        )
        modified_row_ids.add(row["Row ID"])
    cleaned["Postal Code"] = formatted_postal

    # Step 3: Date conversion and chronology validation
    date_invalid_counts: dict[str, int] = {}
    for col in DATE_COLUMNS:
        raw_col = cleaned[col]
        parsed_col = pd.to_datetime(raw_col, errors="coerce")
        unparseable = raw_col.notna() & parsed_col.isna()
        date_invalid_counts[col] = int(unparseable.sum())
        for idx in cleaned.index[unparseable]:
            row = cleaned.loc[idx]
            _record_audit(
                audit_records,
                row,
                action="removed",
                column=col,
                old_value=raw_col.loc[idx],
                new_value=None,
                reason=f"unparseable date value in {col}",
            )
            removed_row_ids.add(row["Row ID"])
        cleaned[col] = parsed_col

    valid_after_dates = pd.Series(True, index=cleaned.index)
    for col in DATE_COLUMNS:
        valid_after_dates &= cleaned[col].notna() | df.loc[cleaned.index, col].isna()

    chronology_bad_mask = (
        cleaned["Order Date"].notna()
        & cleaned["Ship Date"].notna()
        & (cleaned["Ship Date"] < cleaned["Order Date"])
    )
    ship_before_order_count = int(chronology_bad_mask.sum())
    for idx in cleaned.index[chronology_bad_mask]:
        row = cleaned.loc[idx]
        _record_audit(
            audit_records,
            row,
            action="removed",
            column="Ship Date",
            old_value=f"Order={row['Order Date'].date()}, Ship={row['Ship Date'].date()}",
            new_value=None,
            reason="invalid chronology: Ship Date precedes Order Date",
        )
        removed_row_ids.add(row["Row ID"])
    valid_after_dates &= ~chronology_bad_mask
    cleaned = cleaned.loc[valid_after_dates].copy()

    # Step 4: Numerical validation (preserve negative Profit!)
    for col in ("Sales", "Quantity", "Discount", "Profit"):
        cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce")

    invalid_num_indices: set[Any] = set()
    invalid_numeric_reasons: dict[str, int] = {
        "invalid_sales": 0,
        "invalid_quantity": 0,
        "invalid_discount": 0,
        "invalid_profit": 0,
    }

    bad_sales = cleaned["Sales"].isna() | ~np.isfinite(cleaned["Sales"]) | (cleaned["Sales"] <= 0)
    invalid_numeric_reasons["invalid_sales"] = int(bad_sales.sum())
    for idx in cleaned.index[bad_sales]:
        row = cleaned.loc[idx]
        _record_audit(
            audit_records,
            row,
            action="removed",
            column="Sales",
            old_value=df.loc[idx, "Sales"],
            new_value=None,
            reason="invalid Sales value (missing, non-finite, or <= 0)",
        )
        invalid_num_indices.add(idx)
        removed_row_ids.add(row["Row ID"])

    bad_qty = (
        cleaned["Quantity"].isna()
        | ~np.isfinite(cleaned["Quantity"])
        | (cleaned["Quantity"] <= 0)
        | (cleaned["Quantity"] % 1 != 0)
    )
    invalid_numeric_reasons["invalid_quantity"] = int(bad_qty.sum())
    for idx in cleaned.index[bad_qty]:
        if idx not in invalid_num_indices:
            row = cleaned.loc[idx]
            _record_audit(
                audit_records,
                row,
                action="removed",
                column="Quantity",
                old_value=df.loc[idx, "Quantity"],
                new_value=None,
                reason="invalid Quantity value (missing, non-positive, or non-integer)",
            )
            invalid_num_indices.add(idx)
            removed_row_ids.add(row["Row ID"])

    bad_discount = (
        cleaned["Discount"].isna()
        | ~np.isfinite(cleaned["Discount"])
        | (cleaned["Discount"] < 0)
        | (cleaned["Discount"] > 1)
    )
    invalid_numeric_reasons["invalid_discount"] = int(bad_discount.sum())
    for idx in cleaned.index[bad_discount]:
        if idx not in invalid_num_indices:
            row = cleaned.loc[idx]
            _record_audit(
                audit_records,
                row,
                action="removed",
                column="Discount",
                old_value=df.loc[idx, "Discount"],
                new_value=None,
                reason="invalid Discount value (missing or outside [0, 1])",
            )
            invalid_num_indices.add(idx)
            removed_row_ids.add(row["Row ID"])

    bad_profit = cleaned["Profit"].isna() | ~np.isfinite(cleaned["Profit"])
    invalid_numeric_reasons["invalid_profit"] = int(bad_profit.sum())
    for idx in cleaned.index[bad_profit]:
        if idx not in invalid_num_indices:
            row = cleaned.loc[idx]
            _record_audit(
                audit_records,
                row,
                action="removed",
                column="Profit",
                old_value=df.loc[idx, "Profit"],
                new_value=None,
                reason="invalid Profit value (missing or non-finite)",
            )
            invalid_num_indices.add(idx)
            removed_row_ids.add(row["Row ID"])

    if invalid_num_indices:
        cleaned = cleaned.drop(index=list(invalid_num_indices)).copy()

    cleaned["Quantity"] = cleaned["Quantity"].astype("int64")

    # Step 5: Handle any remaining missing values explicitly
    missing_handled_removed = 0
    missing_handled_imputed = 0
    critical_null_mask = cleaned[list(CRITICAL_NON_NULL_COLUMNS)].isna().any(axis=1)
    for idx in cleaned.index[critical_null_mask]:
        row = cleaned.loc[idx]
        null_cols = [c for c in CRITICAL_NON_NULL_COLUMNS if pd.isna(row[c])]
        _record_audit(
            audit_records,
            row,
            action="removed",
            column=", ".join(null_cols),
            old_value="NaN",
            new_value=None,
            reason=f"missing critical field(s): {', '.join(null_cols)}",
        )
        removed_row_ids.add(row["Row ID"])
        missing_handled_removed += 1
    if critical_null_mask.any():
        cleaned = cleaned.loc[~critical_null_mask].copy()

    optional_text_cols = [c for c in text_columns if c not in CRITICAL_NON_NULL_COLUMNS]
    for col in optional_text_cols:
        null_mask = cleaned[col].isna()
        if null_mask.any():
            for idx in cleaned.index[null_mask]:
                row = cleaned.loc[idx]
                _record_audit(
                    audit_records,
                    row,
                    action="modified",
                    column=col,
                    old_value="NaN",
                    new_value="Unknown",
                    reason=f"imputed missing optional text value in {col}",
                )
                modified_row_ids.add(row["Row ID"])
                missing_handled_imputed += 1
            cleaned.loc[null_mask, col] = "Unknown"

    # Step 6: Duplicate transaction removal (exact match excluding Row ID)
    business_cols = [col for col in cleaned.columns if col != "Row ID"]
    exact_dup_mask = cleaned.duplicated(subset=business_cols, keep="first")
    removed_exact_dups = int(exact_dup_mask.sum())

    if removed_exact_dups > 0:
        first_occurrences = cleaned.loc[~exact_dup_mask].drop_duplicates(
            subset=business_cols, keep="first"
        )
        key_to_kept_id = {
            tuple(row[c] for c in business_cols): row["Row ID"]
            for _, row in first_occurrences.iterrows()
        }
        for idx in cleaned.index[exact_dup_mask]:
            row = cleaned.loc[idx]
            key = tuple(row[c] for c in business_cols)
            kept_row_id = key_to_kept_id.get(key)
            _record_audit(
                audit_records,
                row,
                action="removed",
                column="ALL_BUSINESS_COLUMNS",
                old_value=(
                    f"Row ID={row['Row ID']} "
                    f"(Sales={row['Sales']}, Qty={row['Quantity']}, Profit={row['Profit']})"
                ),
                new_value=f"Retained Row ID={kept_row_id}",
                reason=(
                    "exact duplicate transaction across all columns excluding Row ID; "
                    f"retained first occurrence (Row ID {kept_row_id})"
                ),
            )
            removed_row_ids.add(row["Row ID"])
        cleaned = cleaned.loc[~exact_dup_mask].copy()

    # Step 6b: Inspect and flag remaining duplicate (Order ID, Product ID) rows (DO NOT remove)
    split_pair_mask = cleaned.duplicated(subset=["Order ID", "Product ID"], keep=False)
    for idx in cleaned.index[split_pair_mask]:
        row = cleaned.loc[idx]
        _record_audit(
            audit_records,
            row,
            action="flagged",
            column="Order ID, Product ID",
            old_value=(
                f"Qty={row['Quantity']}, Sales={row['Sales']}, "
                f"Discount={row['Discount']}, Profit={row['Profit']}"
            ),
            new_value="retained",
            reason=(
                "repeated (Order ID, Product ID) with distinct transaction values; "
                "retained as legitimate split line item"
            ),
        )
        flagged_row_ids.add(row["Row ID"])

    cleaned = cleaned.reset_index(drop=True)
    audit_df = (
        pd.DataFrame(audit_records, columns=list(AUDIT_COLUMNS))
        if audit_records
        else pd.DataFrame(columns=list(AUDIT_COLUMNS))
    )

    remaining_issues = _find_remaining_quality_issues(cleaned)
    metrics: dict[str, Any] = {
        "original_row_count": original_row_count,
        "retained_row_count": int(len(cleaned)),
        "removed_row_count": int(original_row_count - len(cleaned)),
        "removed_exact_duplicates": removed_exact_dups,
        "removed_invalid_dates": int(sum(date_invalid_counts.values()) + ship_before_order_count),
        "removed_invalid_numerics": int(sum(invalid_numeric_reasons.values())),
        "removed_missing_critical": missing_handled_removed,
        "imputed_missing_optional": missing_handled_imputed,
        "modified_unique_rows": len(modified_row_ids - removed_row_ids),
        "flagged_unique_rows": len(flagged_row_ids - removed_row_ids),
        "audit_entry_count": int(len(audit_df)),
        "text_normalization_counts": text_mod_counts,
        "postal_codes_zero_padded": postal_padded_count,
        "invalid_numeric_breakdown": invalid_numeric_reasons,
        "date_invalid_counts": date_invalid_counts,
        "ship_before_order_count": ship_before_order_count,
        "column_count": int(cleaned.shape[1]),
        "remaining_issues": remaining_issues,
        "total_sales_before": round(float(pd.to_numeric(df["Sales"], errors="coerce").sum()), 4),
        "total_sales_after": round(float(cleaned["Sales"].sum()), 4),
        "total_profit_before": round(float(pd.to_numeric(df["Profit"], errors="coerce").sum()), 4),
        "total_profit_after": round(float(cleaned["Profit"].sum()), 4),
    }

    return cleaned, audit_df, metrics


def format_cleaning_report(metrics: dict[str, Any]) -> str:
    """Format the Phase 4 cleaning metrics into a human-readable report."""
    rem = metrics["remaining_issues"]
    lines = [
        "SALESVISION PRO - PHASE 4 DATA CLEANING REPORT",
        "=" * 60,
        f"Original row count            : {metrics['original_row_count']:,}",
        f"Removed row count             : {metrics['removed_row_count']:,}",
        f"Retained row count            : {metrics['retained_row_count']:,}",
        f"Modified unique rows (kept)   : {metrics['modified_unique_rows']:,}",
        f"Flagged unique rows (kept)    : {metrics['flagged_unique_rows']:,}",
        f"Total audit log entries       : {metrics['audit_entry_count']:,}",
        f"Output columns                : {metrics['column_count']}",
        "",
        "FINANCIAL RECONCILIATION",
        "-" * 60,
        f"Total Sales before cleaning   : ${metrics['total_sales_before']:,.4f}",
        f"Total Sales after cleaning    : ${metrics['total_sales_after']:,.4f}",
        f"Total Profit before cleaning  : ${metrics['total_profit_before']:,.4f}",
        f"Total Profit after cleaning   : ${metrics['total_profit_after']:,.4f}",
        "",
        "REMOVED RECORD BREAKDOWN",
        "-" * 60,
        f"Exact duplicate transactions  : {metrics['removed_exact_duplicates']}",
        f"Invalid/unparseable dates     : {metrics['removed_invalid_dates']}",
        f"Invalid numerical records     : {metrics['removed_invalid_numerics']}",
        f"Missing critical key fields   : {metrics['removed_missing_critical']}",
        "",
        "MODIFICATIONS APPLIED",
        "-" * 60,
        f"Postal Codes zero-padded (5d) : {metrics['postal_codes_zero_padded']}",
        f"Missing optional text imputed : {metrics['imputed_missing_optional']}",
        f"Text normalization by column  : {metrics['text_normalization_counts'] or 'None'}",
        "Date columns converted        : Order Date, Ship Date -> datetime64",
        "",
        "NEGATIVE PROFIT POLICY",
        "-" * 60,
        f"Negative profit rows preserved: {rem.get('negative_profit_rows_preserved', 0):,}",
        f"Zero profit rows preserved    : {rem.get('zero_profit_rows_preserved', 0):,}",
        "Reason: Negative profit values represent genuine loss-making sales",
        "        (often linked to heavy discounts), not corrupt records.",
        "",
        "REMAINING SOURCE DATA QUALITY ISSUES (DOCUMENTED, NOT ALTERED)",
        "-" * 60,
        (
            f"Retained split (Order ID, Product ID) pairs: "
            f"{rem.get('retained_split_order_product_pairs', 0)} pairs "
            f"({rem.get('retained_split_order_product_rows', 0)} rows)"
        ),
        (
            f"Product IDs mapped to >1 Product Name      : "
            f"{rem.get('product_ids_with_multiple_names', 0)}"
        ),
        (
            f"Product Names mapped to >1 Product ID      : "
            f"{rem.get('product_names_with_multiple_ids', 0)}"
        ),
        (
            f"Customer IDs mapped to >1 Customer Name    : "
            f"{rem.get('customer_ids_with_multiple_names', 0)}"
        ),
        (
            f"Order IDs with >1 Customer ID              : "
            f"{rem.get('order_ids_with_multiple_customer_id', 0)}"
        ),
        (
            f"Order IDs with >1 Order Date               : "
            f"{rem.get('order_ids_with_multiple_order_date', 0)}"
        ),
        (
            f"Order IDs with >1 City                     : "
            f"{rem.get('order_ids_with_multiple_city', 0)}"
        ),
        (
            f"Single-country dataset (United States)     : "
            f"{rem.get('constant_country_only', False)}"
        ),
        "",
    ]
    return "\n".join(lines)


def save_cleaning_outputs(
    cleaned_df: pd.DataFrame,
    audit_df: pd.DataFrame,
    metrics: dict[str, Any],
    cleaned_path: str | Path = DEFAULT_CLEANED_DATA_PATH,
    report_path: str | Path = DEFAULT_CLEANING_REPORT_PATH,
    audit_path: str | Path = DEFAULT_CLEANING_AUDIT_PATH,
) -> dict[str, Path]:
    """Persist cleaned dataset, record-level audit CSV, and cleaning report."""
    c_path = Path(cleaned_path)
    r_path = Path(report_path)
    a_path = Path(audit_path)

    c_path.parent.mkdir(parents=True, exist_ok=True)
    r_path.parent.mkdir(parents=True, exist_ok=True)
    a_path.parent.mkdir(parents=True, exist_ok=True)

    cleaned_df.to_csv(c_path, index=False, encoding="utf-8", date_format="%Y-%m-%d")
    audit_df.to_csv(a_path, index=False, encoding="utf-8")
    r_path.write_text(format_cleaning_report(metrics), encoding="utf-8")

    return {
        "cleaned_data": c_path,
        "cleaning_audit": a_path,
        "cleaning_report": r_path,
    }


def run_cleaning_pipeline(
    raw_path: str | Path = DEFAULT_RAW_DATA_PATH,
    cleaned_path: str | Path = DEFAULT_CLEANED_DATA_PATH,
    report_path: str | Path = DEFAULT_CLEANING_REPORT_PATH,
    audit_path: str | Path = DEFAULT_CLEANING_AUDIT_PATH,
    encoding: str = DEFAULT_ENCODING,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any], dict[str, Path]]:
    """Run the full Phase 4 cleaning pipeline from raw CSV to persisted outputs."""
    raw_df = load_superstore_data(file_path=raw_path, encoding=encoding)
    cleaned_df, audit_df, metrics = clean_sales_data(raw_df)
    paths = save_cleaning_outputs(
        cleaned_df=cleaned_df,
        audit_df=audit_df,
        metrics=metrics,
        cleaned_path=cleaned_path,
        report_path=report_path,
        audit_path=audit_path,
    )
    return cleaned_df, audit_df, metrics, paths


if __name__ == "__main__":
    _, _, cleaning_metrics, out_paths = run_cleaning_pipeline()
    print(
        f"Cleaned {cleaning_metrics['original_row_count']:,} -> "
        f"{cleaning_metrics['retained_row_count']:,} rows "
        f"(removed {cleaning_metrics['removed_row_count']}, "
        f"modified {cleaning_metrics['modified_unique_rows']}, "
        f"flagged {cleaning_metrics['flagged_unique_rows']})."
    )
    for name, path in out_paths.items():
        print(f"Saved {name}: {path}")
