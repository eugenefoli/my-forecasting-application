"""Tests for preprocessing utilities."""

import io
import numpy as np
import pandas as pd
import pytest

from utils.preprocessing import (
    read_file,
    parse_datetime_column,
    detect_frequency,
    impute,
    validate_series_length,
    data_quality_report,
    prepare_series,
    MIN_SERIES_LENGTH,
)


class TestReadFile:
    def test_reads_csv(self):
        csv_bytes = b"date,value\n2023-01-01,10\n2023-01-02,20\n"
        df = read_file(csv_bytes, "test.csv")
        assert list(df.columns) == ["date", "value"]
        assert len(df) == 2

    def test_reads_excel(self, tmp_path):
        df_orig = pd.DataFrame({"date": ["2023-01-01"], "value": [42]})
        path = tmp_path / "test.xlsx"
        df_orig.to_excel(path, index=False)
        with open(path, "rb") as f:
            content = f.read()
        df = read_file(content, "test.xlsx")
        assert "value" in df.columns


class TestParseDatetimeColumn:
    def test_converts_to_datetime(self):
        df = pd.DataFrame({"date": ["2023-01-01", "2023-01-02"], "val": [1, 2]})
        df_out = parse_datetime_column(df, "date")
        assert pd.api.types.is_datetime64_any_dtype(df_out["date"])

    def test_sorts_ascending(self):
        df = pd.DataFrame({"date": ["2023-01-03", "2023-01-01", "2023-01-02"], "val": [3, 1, 2]})
        df_out = parse_datetime_column(df, "date")
        assert df_out["val"].tolist() == [1, 2, 3]


class TestDetectFrequency:
    def test_daily(self):
        ds = pd.date_range("2023-01-01", periods=30, freq="D")
        assert detect_frequency(pd.Series(ds)) == "D"

    def test_weekly(self):
        ds = pd.date_range("2023-01-02", periods=26, freq="W")
        result = detect_frequency(pd.Series(ds))
        assert result.startswith("W")

    def test_monthly(self):
        ds = pd.date_range("2023-01-01", periods=24, freq="MS")
        result = detect_frequency(pd.Series(ds))
        assert result in ("MS", "M")


class TestImpute:
    def test_ffill(self, series_with_missing):
        result = impute(series_with_missing, "ffill")
        assert result.isna().sum() == 0

    def test_linear(self, series_with_missing):
        result = impute(series_with_missing, "linear")
        assert result.isna().sum() == 0

    def test_zero(self):
        s = pd.Series([1.0, np.nan, 3.0])
        result = impute(s, "zero")
        assert result[1] == 0.0

    def test_unknown_strategy_raises(self):
        with pytest.raises(ValueError):
            impute(pd.Series([1.0, 2.0]), "unknown")


class TestValidateSeriesLength:
    def test_passes_with_enough_data(self, daily_series):
        validate_series_length(daily_series)  # should not raise

    def test_raises_when_too_short(self):
        short = pd.Series([1.0, 2.0, 3.0])
        with pytest.raises(ValueError, match="minimum required"):
            validate_series_length(short)


class TestDataQualityReport:
    def test_no_issues_on_clean_data(self, daily_series):
        df = pd.DataFrame({"date": daily_series.index, "value": daily_series.values})
        report = data_quality_report(df, "date", "value")
        assert report["missing_pct"] == 0.0
        assert report["n_duplicates"] == 0
        assert "detected_frequency" in report

    def test_detects_missing(self, series_with_missing):
        df = pd.DataFrame({"date": series_with_missing.index, "value": series_with_missing.values})
        report = data_quality_report(df, "date", "value")
        assert report["missing_pct"] > 0


class TestPrepareSeries:
    def test_returns_tuple_of_three(self, multicolumn_df):
        dates, values, freq = prepare_series(multicolumn_df, "date", "sales")
        assert len(dates) == len(values)
        assert isinstance(freq, str)

    def test_no_nans_after_prepare(self, multicolumn_df):
        _, values, _ = prepare_series(multicolumn_df, "date", "sales")
        assert not values.isna().any()
