"""Automated tests for Phase 3: src/data_loader.py."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.data_loader import (
    DEFAULT_RAW_DATA_PATH,
    REQUIRED_COLUMNS,
    generate_phase3_reports,
    inspect_dataset,
    load_csv,
    load_superstore_data,
    validate_required_columns,
)


class TestLoadCsv:
    """Tests for CSV loading, encoding, and error handling."""

    def test_load_real_superstore_cp1252(self) -> None:
        df = load_superstore_data(DEFAULT_RAW_DATA_PATH, encoding="cp1252")
        assert isinstance(df, pd.DataFrame)
        assert df.shape == (9994, 21)
        assert list(df.columns) == list(REQUIRED_COLUMNS)

    def test_load_csv_supports_cp1252_special_chars(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "latin.csv"
        csv_file.write_bytes("name,price\nCaf\xe9\xa0Mug,12.5\n".encode("cp1252"))
        df = load_csv(csv_file, encoding="cp1252", required_columns=["name", "price"])
        assert len(df) == 1
        assert df.loc[0, "name"] == "Café\xa0Mug"

    def test_load_csv_wrong_encoding_raises_unicode_error(self) -> None:
        with pytest.raises(UnicodeDecodeError):
            load_csv(DEFAULT_RAW_DATA_PATH, encoding="utf-8")

    def test_load_csv_invalid_encoding_name_raises_value_error(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "ok.csv"
        csv_file.write_text("a,b\n1,2\n", encoding="utf-8")
        with pytest.raises(ValueError, match="Invalid encoding"):
            load_csv(csv_file, encoding="not-a-real-encoding")

    def test_load_csv_missing_file_raises(self, tmp_path: Path) -> None:
        missing = tmp_path / "does_not_exist.csv"
        with pytest.raises(FileNotFoundError):
            load_csv(missing)

    def test_load_csv_empty_zero_byte_file_raises(self, tmp_path: Path) -> None:
        empty_file = tmp_path / "empty.csv"
        empty_file.write_text("", encoding="utf-8")
        with pytest.raises(ValueError, match="empty"):
            load_csv(empty_file)

    def test_load_csv_header_only_dataset_raises(self, tmp_path: Path) -> None:
        header_only = tmp_path / "header_only.csv"
        header_only.write_text("Order ID,Sales\n", encoding="utf-8")
        with pytest.raises(ValueError, match="0 data rows"):
            load_csv(header_only)

    def test_load_csv_missing_required_columns_raises(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "bad_cols.csv"
        csv_file.write_text("Order ID,Sales\nCA-1,100.0\n", encoding="utf-8")
        with pytest.raises(ValueError, match="Missing required column"):
            load_csv(csv_file, required_columns=["Order ID", "Sales", "Profit"])

    @pytest.mark.parametrize("bad_path", [123, None, ["a.csv"]])
    def test_load_csv_incorrect_input_type_raises(self, bad_path: object) -> None:
        with pytest.raises(TypeError):
            load_csv(bad_path)  # type: ignore[arg-type]

    def test_load_csv_blank_path_raises(self) -> None:
        with pytest.raises(ValueError, match="empty"):
            load_csv("   ")

    def test_load_csv_directory_path_raises(self, tmp_path: Path) -> None:
        with pytest.raises(ValueError, match="not a file"):
            load_csv(tmp_path)

    def test_validate_required_columns_rejects_non_dataframe(self) -> None:
        with pytest.raises(TypeError):
            validate_required_columns("not-a-df", ["a"])  # type: ignore[arg-type]

    def test_validate_required_columns_rejects_single_string(self) -> None:
        df = pd.DataFrame({"a": [1]})
        with pytest.raises(TypeError):
            validate_required_columns(df, "a")


class TestInspectDataset:
    """Tests for dataset inspection diagnostics and report exports."""

    def test_inspect_real_dataset_metrics(self) -> None:
        df = load_superstore_data(DEFAULT_RAW_DATA_PATH)
        info = inspect_dataset(df)

        assert info["n_rows"] == 9994
        assert info["n_cols"] == 21
        assert info["total_missing_values"] == 0
        assert info["duplicate_rows_all"] == 0
        assert info["duplicate_rows_excl_row_id"] == 1
        assert info["duplicate_order_product_pairs"] == 8
        assert info["short_postal_codes"] == 449
        assert info["whitespace_issues"] == {"Product Name": 16}
        assert info["date_ranges"]["Order Date"]["min"] == "2014-01-03"
        assert info["date_ranges"]["Order Date"]["max"] == "2017-12-30"
        assert info["date_ranges"]["Ship Date"]["min"] == "2014-01-07"
        assert info["date_ranges"]["Ship Date"]["max"] == "2018-01-05"
        assert info["invalid_ship_dates"] == 0
        assert info["memory_usage_bytes"] > 0

    def test_inspect_rejects_empty_and_invalid_input(self) -> None:
        with pytest.raises(ValueError, match="empty"):
            inspect_dataset(pd.DataFrame())
        with pytest.raises(TypeError):
            inspect_dataset([1, 2, 3])  # type: ignore[arg-type]

    def test_generate_phase3_reports_creates_all_files(self, tmp_path: Path) -> None:
        df = load_superstore_data(DEFAULT_RAW_DATA_PATH).head(25)
        paths = generate_phase3_reports(df, output_dir=tmp_path)
        expected = {
            "data_overview",
            "data_quality_summary",
            "column_summary",
            "numerical_summary",
            "categorical_summary",
        }
        assert set(paths.keys()) == expected
        for path in paths.values():
            assert path.exists()
            assert path.stat().st_size > 0
