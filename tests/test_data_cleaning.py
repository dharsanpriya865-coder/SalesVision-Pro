"""Automated tests for Phase 4: src/data_cleaning.py."""

from __future__ import annotations

import pandas as pd
import pytest

from src.data_cleaning import clean_sales_data, format_postal_code
from src.data_loader import DEFAULT_RAW_DATA_PATH, load_superstore_data


def _make_sample_df(rows: list[dict[str, object]]) -> pd.DataFrame:
    """Create a minimal valid Superstore-schema DataFrame for unit tests."""
    base = {
        "Row ID": 1,
        "Order ID": "CA-2017-100001",
        "Order Date": "1/10/2017",
        "Ship Date": "1/14/2017",
        "Ship Mode": "Standard Class",
        "Customer ID": "AB-10001",
        "Customer Name": "Jane Doe",
        "Segment": "Consumer",
        "Country": "United States",
        "City": "Boston",
        "State": "Massachusetts",
        "Postal Code": 2110,
        "Region": "East",
        "Product ID": "OFF-PA-10000001",
        "Category": "Office Supplies",
        "Sub-Category": "Paper",
        "Product Name": "Copy Paper",
        "Sales": 50.0,
        "Quantity": 2,
        "Discount": 0.0,
        "Profit": 15.0,
    }
    records = []
    for i, overrides in enumerate(rows, start=1):
        rec = dict(base)
        rec["Row ID"] = i
        rec.update(overrides)
        records.append(rec)
    return pd.DataFrame(records)


class TestPostalCodeFormatting:
    """Tests for Postal Code zero-padding and validation."""

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            (1040, "01040"),
            ("2110", "02110"),
            ("10024", "10024"),
            ("07008", "07008"),
            ("90210.0", "90210"),
            ("abc", None),
            ("123456", None),
            (None, None),
        ],
    )
    def test_format_postal_code(self, raw: object, expected: str | None) -> None:
        assert format_postal_code(raw) == expected


class TestCleanSalesDataSynthetic:
    """Focused unit tests verifying each cleaning business rule."""

    def test_removes_exact_duplicate_keeps_split_line_item(self) -> None:
        df = _make_sample_df(
            [
                {"Order ID": "O-1", "Product ID": "P-1", "Sales": 100.0, "Quantity": 2, "Profit": 20.0},
                {"Order ID": "O-1", "Product ID": "P-1", "Sales": 100.0, "Quantity": 2, "Profit": 20.0},
                {"Order ID": "O-2", "Product ID": "P-2", "Sales": 50.0, "Quantity": 1, "Profit": 10.0},
                {"Order ID": "O-2", "Product ID": "P-2", "Sales": 150.0, "Quantity": 3, "Profit": 30.0},
            ]
        )
        cleaned, audit, metrics = clean_sales_data(df)
        assert len(cleaned) == 3
        assert metrics["removed_exact_duplicates"] == 1
        assert (cleaned["Order ID"] == "O-2").sum() == 2
        assert (audit["action"] == "removed").sum() == 1
        assert (audit["action"] == "flagged").sum() == 2

    def test_normalizes_whitespace_nbsp_and_postal_code(self) -> None:
        df = _make_sample_df(
            [
                {
                    "Product Name": "  Widget\xa0Pro   Max  ",
                    "Postal Code": 1040,
                }
            ]
        )
        cleaned, audit, metrics = clean_sales_data(df)
        assert cleaned.loc[0, "Product Name"] == "Widget Pro Max"
        assert cleaned.loc[0, "Postal Code"] == "01040"
        assert metrics["postal_codes_zero_padded"] == 1
        assert metrics["text_normalization_counts"]["Product Name"] == 1
        assert len(audit[audit["action"] == "modified"]) == 2

    def test_preserves_negative_profit_and_removes_invalid_records(self) -> None:
        df = _make_sample_df(
            [
                {"Profit": -45.5, "Sales": 100.0, "Quantity": 2, "Discount": 0.5},
                {"Sales": 0.0, "Profit": 0.0},
                {"Quantity": -1, "Sales": 10.0},
                {"Discount": 1.2, "Sales": 10.0},
                {"Order Date": "bad-date", "Sales": 10.0},
                {"Order Date": "2/10/2017", "Ship Date": "2/5/2017", "Sales": 10.0},
            ]
        )
        cleaned, audit, metrics = clean_sales_data(df)
        assert len(cleaned) == 1
        assert cleaned.loc[0, "Profit"] == -45.5
        assert metrics["removed_row_count"] == 5
        assert metrics["removed_invalid_dates"] == 2
        assert metrics["removed_invalid_numerics"] == 3
        assert (audit["action"] == "removed").sum() == 5

    def test_missing_value_handling_optional_vs_critical(self) -> None:
        df = _make_sample_df(
            [
                {"Customer Name": None},
                {"Order ID": None},
            ]
        )
        cleaned, _, metrics = clean_sales_data(df)
        assert len(cleaned) == 1
        assert cleaned.loc[0, "Customer Name"] == "Unknown"
        assert metrics["imputed_missing_optional"] == 1
        assert metrics["removed_missing_critical"] == 1

    def test_does_not_mutate_input_dataframe(self) -> None:
        df = _make_sample_df([{"Product Name": "  Trim Me ", "Postal Code": 2110}])
        snapshot = df.copy(deep=True)
        clean_sales_data(df)
        pd.testing.assert_frame_equal(df, snapshot)

    def test_rejects_empty_and_wrong_type(self) -> None:
        with pytest.raises(ValueError, match="empty"):
            clean_sales_data(pd.DataFrame())
        with pytest.raises(TypeError):
            clean_sales_data({"a": [1]})  # type: ignore[arg-type]


class TestCleanSalesDataReal:
    """Integration validation against the real Sample_Superstore dataset."""

    def test_real_dataset_cleaning_integrity(self) -> None:
        raw = load_superstore_data(DEFAULT_RAW_DATA_PATH)
        cleaned, audit, metrics = clean_sales_data(raw)

        assert metrics["original_row_count"] == 9994
        assert metrics["removed_exact_duplicates"] == 1
        assert metrics["removed_row_count"] == 1
        assert len(cleaned) == 9993
        assert cleaned.shape[1] == 21
        assert cleaned.isna().sum().sum() == 0
        assert (cleaned["Postal Code"].str.len() == 5).all()
        assert (cleaned["Postal Code"].str.isdigit()).all()
        assert pd.api.types.is_datetime64_any_dtype(cleaned["Order Date"])
        assert pd.api.types.is_datetime64_any_dtype(cleaned["Ship Date"])
        assert (cleaned["Ship Date"] >= cleaned["Order Date"]).all()
        assert (cleaned["Profit"] < 0).sum() == (raw["Profit"] < 0).sum() - 1
        assert cleaned["Product Name"].eq(cleaned["Product Name"].str.strip()).all()
        assert not cleaned["Product Name"].str.contains("\xa0").any()
        assert metrics["remaining_issues"]["retained_split_order_product_pairs"] == 7
        assert metrics["remaining_issues"]["product_ids_with_multiple_names"] == 32
        assert not audit.empty
        assert set(audit["action"].unique()).issubset({"removed", "modified", "flagged"})
