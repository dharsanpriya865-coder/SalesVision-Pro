"""Automated tests for Phase 5: src/data_preprocessing.py."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.data_cleaning import DEFAULT_CLEANED_DATA_PATH, clean_sales_data
from src.data_loader import DEFAULT_RAW_DATA_PATH, load_superstore_data
from src.data_preprocessing import (
    DEFAULT_ML_CATEGORICAL_FEATURES,
    DEFAULT_ML_NUMERIC_FEATURES,
    ENGINEERED_DATE_FEATURES,
    IDENTIFIER_COLUMNS,
    add_date_features,
    build_feature_summary,
    build_ml_preprocessor,
    load_cleaned_data,
    prepare_ml_features,
    validate_preprocessed_data,
)


@pytest.fixture(scope="module")
def cleaned_df() -> pd.DataFrame:
    """Provide the cleaned Superstore DataFrame for preprocessing tests."""
    if DEFAULT_CLEANED_DATA_PATH.exists():
        return load_cleaned_data(DEFAULT_CLEANED_DATA_PATH)
    raw = load_superstore_data(DEFAULT_RAW_DATA_PATH)
    cleaned, _, _ = clean_sales_data(raw)
    return cleaned


class TestDateFeatureEngineering:
    """Tests for datetime conversion and calendar feature generation."""

    def test_add_date_features_creates_expected_columns(self, cleaned_df: pd.DataFrame) -> None:
        result = add_date_features(cleaned_df)
        for col in ENGINEERED_DATE_FEATURES:
            assert col in result.columns
        assert "Shipping Days" in result.columns
        assert pd.api.types.is_datetime64_any_dtype(result["Order Date"])
        assert pd.api.types.is_datetime64_any_dtype(result["Ship Date"])
        assert result.shape[0] == cleaned_df.shape[0]

    def test_date_feature_values_are_accurate(self) -> None:
        sample = pd.DataFrame(
            {
                "Order Date": ["2017-12-30"],
                "Ship Date": ["2018-01-03"],
                "Postal Code": ["01040"],
            }
        )
        out = add_date_features(sample)
        assert out.loc[0, "Order Year"] == 2017
        assert out.loc[0, "Order Month"] == "December"
        assert out.loc[0, "Month Number"] == 12
        assert out.loc[0, "Quarter"] == "Q4"
        assert out.loc[0, "Day"] == 30
        assert out.loc[0, "Day of Week"] == "Saturday"
        assert out.loc[0, "Shipping Days"] == 4

    def test_validate_preprocessed_data_passes(self, cleaned_df: pd.DataFrame) -> None:
        prep = add_date_features(cleaned_df)
        info = validate_preprocessed_data(prep)
        assert info["validation_passed"] is True
        assert info["n_rows"] == 9993
        assert info["n_cols"] == 28
        assert info["total_missing_values"] == 0
        assert info["order_year_values"] == [2014, 2015, 2016, 2017]

    def test_validate_rejects_bad_postal_or_missing_feature(self, cleaned_df: pd.DataFrame) -> None:
        with pytest.raises(ValueError, match="Missing engineered date feature"):
            validate_preprocessed_data(cleaned_df)
        prep = add_date_features(cleaned_df).copy()
        prep.loc[0, "Postal Code"] = "1234"
        with pytest.raises(ValueError, match="5-digit"):
            validate_preprocessed_data(prep)


class TestMlPreprocessingPipeline:
    """Tests for Scikit-learn preprocessing, leakage prevention, and consistency."""

    def test_prevents_target_leakage(self) -> None:
        with pytest.raises(ValueError, match="Target leakage"):
            build_ml_preprocessor(
                numeric_features=("Sales", "Profit"),
                target_column="Profit",
            )

    def test_rejects_identifier_columns_in_ml_features(self) -> None:
        for id_col in ("Order ID", "Customer ID", "Product ID"):
            with pytest.raises(ValueError, match="Identifier"):
                build_ml_preprocessor(categorical_features=(id_col,))

    def test_prepare_ml_features_shapes_scaling_and_no_nans(
        self, cleaned_df: pd.DataFrame
    ) -> None:
        prep = add_date_features(cleaned_df)
        result = prepare_ml_features(prep, target_column="Profit", test_size=0.2, random_state=42)

        assert result["train_shape"][0] + result["test_shape"][0] == len(prep)
        assert result["train_shape"][1] == result["test_shape"][1]
        assert result["train_has_nan"] is False
        assert result["test_has_nan"] is False
        assert result["train_numeric_max_abs_mean"] < 1e-10
        std_min, std_max = result["train_numeric_std_range"]
        assert np.isclose(std_min, 1.0, atol=1e-6)
        assert np.isclose(std_max, 1.0, atol=1e-6)

        feature_names = result["feature_names"]
        assert "Profit" not in feature_names
        for id_col in IDENTIFIER_COLUMNS:
            assert not any(name.startswith(id_col) for name in feature_names)

    def test_prepare_ml_features_is_reproducible(self, cleaned_df: pd.DataFrame) -> None:
        prep = add_date_features(cleaned_df)
        r1 = prepare_ml_features(prep, random_state=123)
        r2 = prepare_ml_features(prep, random_state=123)
        np.testing.assert_allclose(r1["X_train_transformed"], r2["X_train_transformed"])
        np.testing.assert_allclose(r1["X_test_transformed"], r2["X_test_transformed"])

    def test_feature_summary_covers_all_columns(self, cleaned_df: pd.DataFrame) -> None:
        prep = add_date_features(cleaned_df)
        summary = build_feature_summary(prep)
        assert list(summary["column"]) == list(prep.columns)
        assert (summary.loc[summary["column"] == "Profit", "role"] == "target").all()
        assert (
            summary.loc[summary["column"].isin(IDENTIFIER_COLUMNS), "role"] == "identifier"
        ).all()
        assert (
            summary.loc[summary["column"].isin(DEFAULT_ML_NUMERIC_FEATURES), "role"]
            == "ml_numerical_feature"
        ).all()
        assert (
            summary.loc[summary["column"].isin(DEFAULT_ML_CATEGORICAL_FEATURES), "role"]
            == "ml_categorical_feature"
        ).all()
