"""Phase 5: Data preprocessing, feature engineering, and ML pipeline module."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.data_cleaning import DEFAULT_CLEANED_DATA_PATH
from src.data_loader import DEFAULT_REPORTS_DIR, REQUIRED_COLUMNS, load_csv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PREPROCESSED_DATA_PATH = (
    PROJECT_ROOT / "data" / "processed" / "superstore_preprocessed.csv"
)
DEFAULT_PREPROCESSING_REPORT_PATH = DEFAULT_REPORTS_DIR / "preprocessing_report.txt"
DEFAULT_FEATURE_SUMMARY_PATH = DEFAULT_REPORTS_DIR / "feature_summary.csv"

IDENTIFIER_COLUMNS: tuple[str, ...] = (
    "Row ID",
    "Order ID",
    "Customer ID",
    "Customer Name",
    "Product ID",
    "Product Name",
    "Postal Code",
)
DATE_COLUMNS: tuple[str, ...] = ("Order Date", "Ship Date")
ENGINEERED_DATE_FEATURES: tuple[str, ...] = (
    "Order Year",
    "Order Month",
    "Month Number",
    "Quarter",
    "Day",
    "Day of Week",
)
CONSTANT_COLUMNS: tuple[str, ...] = ("Country",)
HIGH_CARDINALITY_GEO_COLUMNS: tuple[str, ...] = ("City", "State")

DEFAULT_TARGET_COLUMN = "Profit"
DEFAULT_ML_NUMERIC_FEATURES: tuple[str, ...] = (
    "Sales",
    "Quantity",
    "Discount",
    "Order Year",
    "Month Number",
    "Day",
)
DEFAULT_ML_CATEGORICAL_FEATURES: tuple[str, ...] = (
    "Ship Mode",
    "Segment",
    "Region",
    "Category",
    "Sub-Category",
    "Order Month",
    "Quarter",
    "Day of Week",
)
POST_SHIPMENT_COLUMNS: tuple[str, ...] = ("Ship Date", "Shipping Days")


def load_cleaned_data(
    file_path: str | Path = DEFAULT_CLEANED_DATA_PATH,
) -> pd.DataFrame:
    """Load the Phase 4 cleaned CSV preserving Postal Code leading zeros."""
    df = load_csv(
        file_path=file_path,
        encoding="utf-8",
        required_columns=REQUIRED_COLUMNS,
        dtype={"Postal Code": str},
    )
    df["Postal Code"] = df["Postal Code"].astype(str).str.zfill(5)
    for col in DATE_COLUMNS:
        df[col] = pd.to_datetime(df[col], errors="raise")
    return df


def add_date_features(df: pd.DataFrame) -> pd.DataFrame:
    """Convert date columns to datetime and engineer calendar and shipping features."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"df must be a pandas DataFrame, got {type(df).__name__}.")
    if "Order Date" not in df.columns:
        raise ValueError("Missing required column 'Order Date' for feature engineering.")

    result = df.copy(deep=True)
    result["Order Date"] = pd.to_datetime(result["Order Date"], errors="raise")
    if "Ship Date" in result.columns:
        result["Ship Date"] = pd.to_datetime(result["Ship Date"], errors="raise")

    order_dt = result["Order Date"].dt
    result["Order Year"] = order_dt.year.astype("int64")
    result["Order Month"] = order_dt.month_name()
    result["Month Number"] = order_dt.month.astype("int64")
    result["Quarter"] = "Q" + order_dt.quarter.astype(str)
    result["Day"] = order_dt.day.astype("int64")
    result["Day of Week"] = order_dt.day_name()

    if "Ship Date" in result.columns:
        result["Shipping Days"] = (
            (result["Ship Date"] - result["Order Date"]).dt.days.astype("int64")
        )

    return result


def validate_preprocessed_data(df: pd.DataFrame) -> dict[str, Any]:
    """Validate structural and domain constraints of the preprocessed DataFrame."""
    missing_cols = [c for c in ENGINEERED_DATE_FEATURES if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing engineered date feature(s): {', '.join(missing_cols)}")

    if not pd.api.types.is_datetime64_any_dtype(df["Order Date"]):
        raise ValueError("Order Date must have a datetime dtype.")
    if "Ship Date" in df.columns and not pd.api.types.is_datetime64_any_dtype(df["Ship Date"]):
        raise ValueError("Ship Date must have a datetime dtype.")

    if not df["Month Number"].between(1, 12).all():
        raise ValueError("Month Number values must lie in [1, 12].")
    if not df["Day"].between(1, 31).all():
        raise ValueError("Day values must lie in [1, 31].")
    if not df["Quarter"].isin(["Q1", "Q2", "Q3", "Q4"]).all():
        raise ValueError("Quarter values must be in {'Q1', 'Q2', 'Q3', 'Q4'}.")

    null_in_engineered = int(df[list(ENGINEERED_DATE_FEATURES)].isna().sum().sum())
    if null_in_engineered > 0:
        raise ValueError(
            f"Found {null_in_engineered} missing value(s) in engineered date features."
        )

    if "Shipping Days" in df.columns and (df["Shipping Days"] < 0).any():
        raise ValueError("Shipping Days contains negative values.")

    if "Postal Code" in df.columns:
        invalid_zip = int((df["Postal Code"].astype(str).str.len() != 5).sum())
        if invalid_zip > 0:
            raise ValueError(
                f"Found {invalid_zip} Postal Code values without 5-digit formatting."
            )

    return {
        "n_rows": int(df.shape[0]),
        "n_cols": int(df.shape[1]),
        "total_missing_values": int(df.isna().sum().sum()),
        "engineered_features": list(ENGINEERED_DATE_FEATURES)
        + (["Shipping Days"] if "Shipping Days" in df.columns else []),
        "order_year_values": sorted(df["Order Year"].unique().tolist()),
        "validation_passed": True,
    }


def build_ml_preprocessor(
    numeric_features: Sequence[str] = DEFAULT_ML_NUMERIC_FEATURES,
    categorical_features: Sequence[str] = DEFAULT_ML_CATEGORICAL_FEATURES,
    target_column: str = DEFAULT_TARGET_COLUMN,
) -> ColumnTransformer:
    """Build a leakage-free Scikit-learn ``ColumnTransformer`` for future ML tasks.

    Identifier columns, raw dates, constant columns, high-cardinality geography
    columns, and the target column are intentionally dropped via ``remainder='drop'``.
    """
    overlap_target = {target_column} & (set(numeric_features) | set(categorical_features))
    if overlap_target:
        raise ValueError(
            f"Target leakage detected: target column '{target_column}' cannot be an input feature."
        )

    overlap_ids = set(IDENTIFIER_COLUMNS) & (set(numeric_features) | set(categorical_features))
    if overlap_ids:
        raise ValueError(
            f"Identifier column(s) should not be encoded/scaled as ML features: "
            f"{', '.join(sorted(overlap_ids))}"
        )

    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )

    return ColumnTransformer(
        transformers=[
            ("num", numeric_pipeline, list(numeric_features)),
            ("cat", categorical_pipeline, list(categorical_features)),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )


def prepare_ml_features(
    df: pd.DataFrame,
    target_column: str = DEFAULT_TARGET_COLUMN,
    numeric_features: Sequence[str] = DEFAULT_ML_NUMERIC_FEATURES,
    categorical_features: Sequence[str] = DEFAULT_ML_CATEGORICAL_FEATURES,
    test_size: float = 0.2,
    random_state: int = 42,
) -> dict[str, Any]:
    """Split data, fit the ML preprocessor strictly on train, and transform train/test."""
    if target_column not in df.columns:
        raise ValueError(f"Target column '{target_column}' not found in DataFrame.")
    if not (0 < test_size < 1):
        raise ValueError(f"test_size must be strictly between 0 and 1, got {test_size}.")

    feature_cols = list(numeric_features) + list(categorical_features)
    missing_features = [c for c in feature_cols if c not in df.columns]
    if missing_features:
        raise ValueError(f"Missing ML feature column(s): {', '.join(missing_features)}")

    X = df[feature_cols].copy()
    y = df[target_column].copy()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state
    )

    preprocessor = build_ml_preprocessor(
        numeric_features=numeric_features,
        categorical_features=categorical_features,
        target_column=target_column,
    )
    X_train_t = preprocessor.fit_transform(X_train)
    X_test_t = preprocessor.transform(X_test)
    feature_names = preprocessor.get_feature_names_out().tolist()

    n_num = len(numeric_features)
    train_num_means = np.mean(X_train_t[:, :n_num], axis=0)
    train_num_stds = np.std(X_train_t[:, :n_num], axis=0)

    return {
        "X_train_transformed": X_train_t,
        "X_test_transformed": X_test_t,
        "y_train": y_train,
        "y_test": y_test,
        "preprocessor": preprocessor,
        "feature_names": feature_names,
        "numeric_feature_count": n_num,
        "encoded_categorical_feature_count": len(feature_names) - n_num,
        "train_shape": X_train_t.shape,
        "test_shape": X_test_t.shape,
        "train_has_nan": bool(np.isnan(X_train_t).any()),
        "test_has_nan": bool(np.isnan(X_test_t).any()),
        "train_numeric_max_abs_mean": float(np.max(np.abs(train_num_means))),
        "train_numeric_std_range": (float(np.min(train_num_stds)), float(np.max(train_num_stds))),
        "test_size": test_size,
        "random_state": random_state,
        "target_column": target_column,
    }


def build_feature_summary(
    df: pd.DataFrame,
    numeric_features: Sequence[str] = DEFAULT_ML_NUMERIC_FEATURES,
    categorical_features: Sequence[str] = DEFAULT_ML_CATEGORICAL_FEATURES,
    target_column: str = DEFAULT_TARGET_COLUMN,
) -> pd.DataFrame:
    """Create a column-level summary describing roles, transformations, and leakage checks."""
    rows = []
    num_set = set(numeric_features)
    cat_set = set(categorical_features)

    for col in df.columns:
        if col == target_column:
            role = "target"
            strategy = "excluded_from_X"
            leakage_note = "Target variable (never included in features)"
        elif col in IDENTIFIER_COLUMNS:
            role = "identifier"
            strategy = "dropped_in_ml_pipeline"
            leakage_note = "Excluded to avoid memorization and sparse ID encoding"
        elif col in DATE_COLUMNS:
            role = "raw_datetime"
            strategy = "replaced_by_date_features"
            leakage_note = (
                "Post-shipment timestamp; excluded from order-time ML"
                if col == "Ship Date"
                else "Decomposed into calendar features"
            )
        elif col in POST_SHIPMENT_COLUMNS:
            role = "post_shipment_feature"
            strategy = "analytical_only"
            leakage_note = "Known only after shipment; excluded from order-time ML"
        elif col in CONSTANT_COLUMNS:
            role = "constant_categorical"
            strategy = "dropped_in_ml_pipeline"
            leakage_note = "Zero variance (single value: United States)"
        elif col in HIGH_CARDINALITY_GEO_COLUMNS:
            role = "high_cardinality_categorical"
            strategy = "analytical_only"
            leakage_note = "High cardinality; omitted from baseline one-hot pipeline"
        elif col in num_set:
            role = "ml_numerical_feature"
            strategy = "SimpleImputer(median) + StandardScaler"
            leakage_note = "Fit strictly on training split"
        elif col in cat_set:
            role = "ml_categorical_feature"
            strategy = "SimpleImputer(most_frequent) + OneHotEncoder"
            leakage_note = "Fit strictly on training split"
        else:
            role = "other"
            strategy = "not_used"
            leakage_note = "Review before modeling"

        rows.append(
            {
                "column": col,
                "dtype": str(df[col].dtype),
                "role": role,
                "missing_count": int(df[col].isna().sum()),
                "unique_count": int(df[col].nunique(dropna=True)),
                "ml_transform_strategy": strategy,
                "leakage_and_notes": leakage_note,
            }
        )

    return pd.DataFrame(rows)


def format_preprocessing_report(
    validation: dict[str, Any],
    ml_result: dict[str, Any],
) -> str:
    """Format Phase 5 preprocessing and ML pipeline validation results."""
    lines = [
        "SALESVISION PRO - PHASE 5 DATA PREPROCESSING REPORT",
        "=" * 60,
        f"Analytical output dimensions  : {validation['n_rows']:,} rows x {validation['n_cols']} columns",
        f"Total missing values          : {validation['total_missing_values']}",
        f"Order years covered           : {validation['order_year_values']}",
        f"Engineered features added     : {', '.join(validation['engineered_features'])}",
        f"Validation passed             : {validation['validation_passed']}",
        "",
        "SCIKIT-LEARN ML PIPELINE VALIDATION (LEAKAGE-FREE)",
        "-" * 60,
        f"Example target column         : {ml_result['target_column']}",
        (
            f"Train/Test split              : "
            f"{int((1 - ml_result['test_size']) * 100)}/{int(ml_result['test_size'] * 100)} "
            f"(random_state={ml_result['random_state']})"
        ),
        (
            f"Transformed train shape       : "
            f"{ml_result['train_shape'][0]:,} rows x {ml_result['train_shape'][1]} features"
        ),
        (
            f"Transformed test shape        : "
            f"{ml_result['test_shape'][0]:,} rows x {ml_result['test_shape'][1]} features"
        ),
        (
            f"Scaled numerical features     : "
            f"{ml_result['numeric_feature_count']} ({', '.join(DEFAULT_ML_NUMERIC_FEATURES)})"
        ),
        (
            f"One-hot categorical features  : "
            f"{ml_result['encoded_categorical_feature_count']} "
            f"(from {len(DEFAULT_ML_CATEGORICAL_FEATURES)} columns)"
        ),
        f"Train NaN values              : {ml_result['train_has_nan']}",
        f"Test NaN values               : {ml_result['test_has_nan']}",
        f"Train numeric max |mean|      : {ml_result['train_numeric_max_abs_mean']:.6e}",
        (
            f"Train numeric std range       : "
            f"[{ml_result['train_numeric_std_range'][0]:.6f}, "
            f"{ml_result['train_numeric_std_range'][1]:.6f}]"
        ),
        "",
        "EXCLUSIONS & TARGET LEAKAGE SAFEGUARDS",
        "-" * 60,
        f"Identifiers not encoded       : {', '.join(IDENTIFIER_COLUMNS)}",
        f"Constant columns dropped      : {', '.join(CONSTANT_COLUMNS)}",
        f"High-cardinality geo excluded : {', '.join(HIGH_CARDINALITY_GEO_COLUMNS)}",
        f"Post-shipment excluded (ML)   : {', '.join(POST_SHIPMENT_COLUMNS)}",
        "Pipeline fit policy           : fit_transform() on train only; transform() on test",
        "ColumnTransformer remainder   : 'drop' (prevents accidental target/ID inclusion)",
        "",
    ]
    return "\n".join(lines)


def run_preprocessing_pipeline(
    cleaned_path: str | Path = DEFAULT_CLEANED_DATA_PATH,
    preprocessed_path: str | Path = DEFAULT_PREPROCESSED_DATA_PATH,
    report_path: str | Path = DEFAULT_PREPROCESSING_REPORT_PATH,
    feature_summary_path: str | Path = DEFAULT_FEATURE_SUMMARY_PATH,
    target_column: str = DEFAULT_TARGET_COLUMN,
    test_size: float = 0.2,
    random_state: int = 42,
) -> tuple[pd.DataFrame, dict[str, Any], dict[str, Any], dict[str, Path]]:
    """Run the full Phase 5 preprocessing and ML-pipeline verification workflow."""
    cleaned_df = load_cleaned_data(file_path=cleaned_path)
    preprocessed_df = add_date_features(cleaned_df)
    validation = validate_preprocessed_data(preprocessed_df)
    ml_result = prepare_ml_features(
        preprocessed_df,
        target_column=target_column,
        test_size=test_size,
        random_state=random_state,
    )
    feature_summary_df = build_feature_summary(
        preprocessed_df,
        target_column=target_column,
    )

    p_path = Path(preprocessed_path)
    r_path = Path(report_path)
    f_path = Path(feature_summary_path)
    p_path.parent.mkdir(parents=True, exist_ok=True)
    r_path.parent.mkdir(parents=True, exist_ok=True)
    f_path.parent.mkdir(parents=True, exist_ok=True)

    preprocessed_df.to_csv(p_path, index=False, encoding="utf-8", date_format="%Y-%m-%d")
    feature_summary_df.to_csv(f_path, index=False, encoding="utf-8")
    r_path.write_text(format_preprocessing_report(validation, ml_result), encoding="utf-8")

    paths = {
        "preprocessed_data": p_path,
        "preprocessing_report": r_path,
        "feature_summary": f_path,
    }
    return preprocessed_df, validation, ml_result, paths


if __name__ == "__main__":
    prep_df, val_info, ml_info, out_paths = run_preprocessing_pipeline()
    print(
        f"Preprocessed {prep_df.shape[0]:,} rows x {prep_df.shape[1]} columns; "
        f"ML matrix train={ml_info['train_shape']}, test={ml_info['test_shape']}."
    )
    for name, path in out_paths.items():
        print(f"Saved {name}: {path}")
