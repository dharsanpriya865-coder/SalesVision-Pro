"""Phase 3: Data loading, schema validation, and dataset understanding module."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping, Sequence

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "Sample_Superstore.csv"
DEFAULT_REPORTS_DIR = PROJECT_ROOT / "outputs" / "reports"
DEFAULT_ENCODING = "cp1252"

REQUIRED_COLUMNS: tuple[str, ...] = (
    "Row ID",
    "Order ID",
    "Order Date",
    "Ship Date",
    "Ship Mode",
    "Customer ID",
    "Customer Name",
    "Segment",
    "Country",
    "City",
    "State",
    "Postal Code",
    "Region",
    "Product ID",
    "Category",
    "Sub-Category",
    "Product Name",
    "Sales",
    "Quantity",
    "Discount",
    "Profit",
)

DATE_COLUMNS: tuple[str, ...] = ("Order Date", "Ship Date")
NUMERIC_CHECK_COLUMNS: tuple[str, ...] = ("Sales", "Quantity", "Discount", "Profit")


def _validate_file_path(file_path: str | Path) -> Path:
    """Validate that ``file_path`` is a non-empty path pointing to an existing file."""
    if not isinstance(file_path, (str, Path)):
        raise TypeError(
            f"file_path must be a str or pathlib.Path, got {type(file_path).__name__}."
        )
    path_str = str(file_path).strip()
    if not path_str:
        raise ValueError("file_path cannot be empty or whitespace.")

    path = Path(path_str)
    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {path}")
    if not path.is_file():
        raise ValueError(f"Path is not a file: {path}")
    if path.stat().st_size == 0:
        raise ValueError(f"Dataset file is empty (0 bytes): {path}")
    return path


def validate_required_columns(
    df: pd.DataFrame,
    required_columns: Sequence[str],
) -> None:
    """Validate that a DataFrame contains all required columns."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"df must be a pandas DataFrame, got {type(df).__name__}.")
    if isinstance(required_columns, (str, bytes)):
        raise TypeError(
            "required_columns must be a sequence of column names, not a single string."
        )

    missing = [col for col in required_columns if col not in df.columns]
    if missing:
        raise ValueError(
            f"Missing required column(s): {', '.join(missing)}. "
            f"Available columns: {', '.join(map(str, df.columns))}."
        )


def load_csv(
    file_path: str | Path,
    encoding: str = DEFAULT_ENCODING,
    required_columns: Sequence[str] | None = None,
    dtype: Mapping[str, Any] | None = None,
    **read_csv_kwargs: Any,
) -> pd.DataFrame:
    """Load a CSV file into a pandas DataFrame with validation and error handling.

    Parameters
    ----------
    file_path:
        Path to the CSV file.
    encoding:
        Character encoding to use when reading the CSV (defaults to ``"cp1252"``).
    required_columns:
        Optional sequence of column names that must be present in the loaded DataFrame.
    dtype:
        Optional mapping of column names to dtypes passed to ``pandas.read_csv``.
    **read_csv_kwargs:
        Additional keyword arguments forwarded to ``pandas.read_csv``.

    Returns
    -------
    pandas.DataFrame
        The loaded dataset.
    """
    path = _validate_file_path(file_path)

    if not isinstance(encoding, str) or not encoding.strip():
        raise ValueError("encoding must be a non-empty string.")

    try:
        df = pd.read_csv(
            path,
            encoding=encoding,
            dtype=dtype,
            **read_csv_kwargs,
        )
    except LookupError as exc:
        raise ValueError(f"Invalid encoding '{encoding}': {exc}") from exc
    except UnicodeDecodeError as exc:
        raise UnicodeDecodeError(
            exc.encoding,
            exc.object,
            exc.start,
            exc.end,
            f"Failed to decode '{path}' using encoding '{encoding}'. "
            "Try specifying encoding='cp1252' or another compatible encoding.",
        ) from exc
    except pd.errors.EmptyDataError as exc:
        raise ValueError(f"CSV file contains no readable data: {path}") from exc
    except pd.errors.ParserError as exc:
        raise ValueError(f"Failed to parse CSV file '{path}': {exc}") from exc

    if df.empty:
        raise ValueError(f"Loaded dataset contains 0 data rows: {path}")

    if required_columns is not None:
        validate_required_columns(df, required_columns)

    return df


def load_superstore_data(
    file_path: str | Path = DEFAULT_RAW_DATA_PATH,
    encoding: str = DEFAULT_ENCODING,
    preserve_postal_code_str: bool = False,
) -> pd.DataFrame:
    """Load the Sample Superstore dataset and validate its required schema.

    Parameters
    ----------
    file_path:
        Path to ``Sample_Superstore.csv``.
    encoding:
        File encoding (defaults to ``"cp1252"``).
    preserve_postal_code_str:
        If ``True``, read ``Postal Code`` as string to retain raw character values.
    """
    dtype = {"Postal Code": str} if preserve_postal_code_str else None
    return load_csv(
        file_path=file_path,
        encoding=encoding,
        required_columns=REQUIRED_COLUMNS,
        dtype=dtype,
    )


def _classify_columns(df: pd.DataFrame) -> tuple[list[str], list[str]]:
    """Split DataFrame columns into numerical and categorical/other lists."""
    numerical_cols = df.select_dtypes(include=["number"]).columns.tolist()
    categorical_cols = [col for col in df.columns if col not in numerical_cols]
    return numerical_cols, categorical_cols


def inspect_dataset(df: pd.DataFrame) -> dict[str, Any]:
    """Compute structural, statistical, and quality diagnostics for a DataFrame."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"df must be a pandas DataFrame, got {type(df).__name__}.")
    if df.empty:
        raise ValueError("Cannot inspect an empty DataFrame.")

    n_rows, n_cols = df.shape
    numerical_cols, categorical_cols = _classify_columns(df)
    missing_counts = df.isna().sum()
    unique_counts = df.nunique(dropna=True)
    memory_bytes = int(df.memory_usage(deep=True).sum())

    dup_all = int(df.duplicated().sum())
    business_cols = [col for col in df.columns if col != "Row ID"]
    dup_excl_row_id = int(df.duplicated(subset=business_cols).sum())
    dup_order_product = (
        int(df.duplicated(subset=["Order ID", "Product ID"]).sum())
        if {"Order ID", "Product ID"}.issubset(df.columns)
        else None
    )

    # Column summary table
    column_records = []
    for col in df.columns:
        non_null = int(df[col].notna().sum())
        null_count = int(missing_counts[col])
        sample_series = df[col].dropna()
        sample_value = sample_series.iloc[0] if not sample_series.empty else None
        column_records.append(
            {
                "column": col,
                "dtype": str(df[col].dtype),
                "column_group": "numerical" if col in numerical_cols else "categorical",
                "non_null_count": non_null,
                "missing_count": null_count,
                "missing_pct": round((null_count / n_rows) * 100.0, 4),
                "unique_count": int(unique_counts[col]),
                "sample_value": sample_value,
            }
        )
    column_summary_df = pd.DataFrame(column_records)

    # Numerical summary table
    if numerical_cols:
        num_desc = df[numerical_cols].describe().T
        num_desc.index.name = "column"
        num_desc["missing_count"] = missing_counts[numerical_cols].astype(int)
        num_desc["negative_count"] = [int((df[c] < 0).sum()) for c in numerical_cols]
        num_desc["zero_count"] = [int((df[c] == 0).sum()) for c in numerical_cols]
        numerical_summary_df = num_desc.reset_index()
    else:
        numerical_summary_df = pd.DataFrame()

    # Categorical summary table
    cat_records = []
    for col in categorical_cols:
        s = df[col].dropna()
        if s.empty:
            top_val, top_freq, top_pct = None, 0, 0.0
        else:
            vc = s.value_counts()
            top_val = vc.index[0]
            top_freq = int(vc.iloc[0])
            top_pct = round((top_freq / len(s)) * 100.0, 2)
        cat_records.append(
            {
                "column": col,
                "dtype": str(df[col].dtype),
                "non_null_count": int(s.shape[0]),
                "missing_count": int(missing_counts[col]),
                "unique_count": int(unique_counts[col]),
                "top_value": top_val,
                "top_frequency": top_freq,
                "top_pct": top_pct,
            }
        )
    categorical_summary_df = pd.DataFrame(cat_records)

    # Date ranges
    date_ranges: dict[str, dict[str, Any]] = {}
    for col in DATE_COLUMNS:
        if col in df.columns:
            parsed = pd.to_datetime(df[col], errors="coerce")
            min_dt = parsed.min()
            max_dt = parsed.max()
            date_ranges[col] = {
                "min": None if pd.isna(min_dt) else str(min_dt.date()),
                "max": None if pd.isna(max_dt) else str(max_dt.date()),
                "unparseable_count": int(parsed.isna().sum() - missing_counts[col]),
            }

    invalid_ship_dates = None
    if {"Order Date", "Ship Date"}.issubset(df.columns):
        od = pd.to_datetime(df["Order Date"], errors="coerce")
        sd = pd.to_datetime(df["Ship Date"], errors="coerce")
        invalid_ship_dates = int((sd < od).sum())

    # Additional data quality checks
    ws_counts: dict[str, int] = {}
    for col in categorical_cols:
        s = df[col].dropna().astype(str)
        n_ws = int((s != s.str.strip()).sum())
        if n_ws > 0:
            ws_counts[col] = n_ws

    short_postal_codes = None
    if "Postal Code" in df.columns:
        postal_str = df["Postal Code"].dropna().astype(str).str.strip()
        short_postal_codes = int((postal_str.str.len() < 5).sum())

    quality_rows = [
        {"metric": "row_count", "value": n_rows, "notes": "Total loaded records"},
        {"metric": "column_count", "value": n_cols, "notes": "Total columns"},
        {
            "metric": "total_missing_values",
            "value": int(missing_counts.sum()),
            "notes": "Sum of nulls across all columns",
        },
        {
            "metric": "duplicate_rows_all_columns",
            "value": dup_all,
            "notes": "Exact duplicates including Row ID",
        },
        {
            "metric": "duplicate_rows_excluding_row_id",
            "value": dup_excl_row_id,
            "notes": "Exact duplicate transactions across business columns",
        },
        {
            "metric": "duplicate_order_product_pairs",
            "value": dup_order_product if dup_order_product is not None else "N/A",
            "notes": "Repeated (Order ID, Product ID) combinations",
        },
        {
            "metric": "invalid_ship_before_order_count",
            "value": invalid_ship_dates if invalid_ship_dates is not None else "N/A",
            "notes": "Rows where Ship Date < Order Date",
        },
        {
            "metric": "whitespace_affected_cells",
            "value": int(sum(ws_counts.values())),
            "notes": str(ws_counts) if ws_counts else "None",
        },
        {
            "metric": "postal_codes_shorter_than_5_digits",
            "value": short_postal_codes if short_postal_codes is not None else "N/A",
            "notes": "East Coast ZIP codes losing leading zeros when parsed as int",
        },
        {
            "metric": "memory_usage_bytes",
            "value": memory_bytes,
            "notes": f"{memory_bytes / (1024 * 1024):.2f} MiB (deep=True)",
        },
    ]
    if "Profit" in df.columns:
        quality_rows.append(
            {
                "metric": "negative_profit_rows",
                "value": int((df["Profit"] < 0).sum()),
                "notes": "Valid loss-making transactions (must be preserved)",
            }
        )
    data_quality_summary_df = pd.DataFrame(quality_rows)

    return {
        "n_rows": n_rows,
        "n_cols": n_cols,
        "columns": df.columns.tolist(),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "numerical_columns": numerical_cols,
        "categorical_columns": categorical_cols,
        "missing_values": {col: int(cnt) for col, cnt in missing_counts.items()},
        "total_missing_values": int(missing_counts.sum()),
        "duplicate_rows_all": dup_all,
        "duplicate_rows_excl_row_id": dup_excl_row_id,
        "duplicate_order_product_pairs": dup_order_product,
        "unique_values": {col: int(cnt) for col, cnt in unique_counts.items()},
        "memory_usage_bytes": memory_bytes,
        "memory_usage_mb": round(memory_bytes / (1024 * 1024), 4),
        "date_ranges": date_ranges,
        "invalid_ship_dates": invalid_ship_dates,
        "whitespace_issues": ws_counts,
        "short_postal_codes": short_postal_codes,
        "column_summary": column_summary_df,
        "numerical_summary": numerical_summary_df,
        "categorical_summary": categorical_summary_df,
        "data_quality_summary": data_quality_summary_df,
    }


def _display_source_path(source_path: str | Path) -> str:
    """Format source path relative to PROJECT_ROOT to avoid leaking local user dirs."""
    p = Path(source_path)
    try:
        return str(p.resolve().relative_to(PROJECT_ROOT.resolve())).replace("\\", "/")
    except ValueError:
        return p.name


def format_overview_report(
    inspection: Mapping[str, Any],
    source_path: str | Path = DEFAULT_RAW_DATA_PATH,
    encoding: str = DEFAULT_ENCODING,
) -> str:
    """Format the dataset inspection dictionary into a readable text report."""
    lines = [
        "SALESVISION PRO - PHASE 3 DATA OVERVIEW REPORT",
        "=" * 60,
        f"Source File            : {_display_source_path(source_path)}",
        f"Encoding               : {encoding}",
        f"Dimensions             : {inspection['n_rows']:,} rows x {inspection['n_cols']} columns",
        f"Memory Usage           : {inspection['memory_usage_bytes']:,} bytes ({inspection['memory_usage_mb']:.4f} MiB)",
        f"Total Missing Values   : {inspection['total_missing_values']}",
        f"Duplicates (all cols)  : {inspection['duplicate_rows_all']}",
        f"Duplicates (excl RowID): {inspection['duplicate_rows_excl_row_id']}",
        f"Dup (Order, Product)   : {inspection['duplicate_order_product_pairs']}",
        "",
        "NUMERICAL COLUMNS",
        "-" * 60,
        ", ".join(inspection["numerical_columns"]) or "None",
        "",
        "CATEGORICAL COLUMNS",
        "-" * 60,
        ", ".join(inspection["categorical_columns"]) or "None",
        "",
        "DATE RANGES",
        "-" * 60,
    ]
    for col, info in inspection["date_ranges"].items():
        lines.append(
            f"{col}: {info['min']} to {info['max']} (unparseable: {info['unparseable_count']})"
        )
    if inspection["invalid_ship_dates"] is not None:
        lines.append(f"Rows with Ship Date < Order Date: {inspection['invalid_ship_dates']}")

    lines.extend(
        [
            "",
            "COLUMN DATA TYPES & UNIQUE VALUES",
            "-" * 60,
        ]
    )
    for col in inspection["columns"]:
        lines.append(
            f"- {col:<15} | dtype={inspection['dtypes'][col]:<8} | "
            f"missing={inspection['missing_values'][col]:<4} | "
            f"unique={inspection['unique_values'][col]}"
        )

    lines.extend(
        [
            "",
            "DATA QUALITY FLAGS DETECTED",
            "-" * 60,
            f"Leading/trailing whitespace issues: {inspection['whitespace_issues'] or 'None'}",
            f"Postal codes shorter than 5 digits: {inspection['short_postal_codes']}",
            "",
            "STATISTICAL SUMMARY (NUMERICAL)",
            "-" * 60,
            inspection["numerical_summary"].to_string(index=False)
            if not inspection["numerical_summary"].empty
            else "None",
            "",
        ]
    )
    return "\n".join(lines)


def generate_phase3_reports(
    df: pd.DataFrame,
    output_dir: str | Path = DEFAULT_REPORTS_DIR,
    source_path: str | Path = DEFAULT_RAW_DATA_PATH,
    encoding: str = DEFAULT_ENCODING,
) -> dict[str, Path]:
    """Generate and persist all Phase 3 inspection reports."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    inspection = inspect_dataset(df)

    paths = {
        "data_overview": out_dir / "data_overview.txt",
        "data_quality_summary": out_dir / "data_quality_summary.csv",
        "column_summary": out_dir / "column_summary.csv",
        "numerical_summary": out_dir / "numerical_summary.csv",
        "categorical_summary": out_dir / "categorical_summary.csv",
    }

    paths["data_overview"].write_text(
        format_overview_report(inspection, source_path=source_path, encoding=encoding),
        encoding="utf-8",
    )
    inspection["data_quality_summary"].to_csv(paths["data_quality_summary"], index=False)
    inspection["column_summary"].to_csv(paths["column_summary"], index=False)
    inspection["numerical_summary"].to_csv(paths["numerical_summary"], index=False)
    inspection["categorical_summary"].to_csv(paths["categorical_summary"], index=False)
    return paths


def run_data_loading_pipeline(
    raw_path: str | Path = DEFAULT_RAW_DATA_PATH,
    reports_dir: str | Path = DEFAULT_REPORTS_DIR,
    encoding: str = DEFAULT_ENCODING,
) -> tuple[pd.DataFrame, dict[str, Path]]:
    """Load the raw Superstore dataset and emit all Phase 3 reports."""
    df = load_superstore_data(file_path=raw_path, encoding=encoding)
    report_paths = generate_phase3_reports(
        df=df,
        output_dir=reports_dir,
        source_path=raw_path,
        encoding=encoding,
    )
    return df, report_paths


if __name__ == "__main__":
    loaded_df, generated_paths = run_data_loading_pipeline()
    print(f"Loaded {loaded_df.shape[0]:,} rows x {loaded_df.shape[1]} columns.")
    for name, path in generated_paths.items():
        print(f"Saved {name}: {path}")
