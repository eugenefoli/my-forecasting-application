"""
Preprocessing utilities:
  - CSV / Excel ingestion
  - Datetime column detection & parsing
  - Frequency auto-detection (D / W / MS / QS / AS and sub-daily)
  - Basic imputation (forward fill, linear interpolation)
  - Data quality report
"""

from __future__ import annotations

import io
from typing import Literal

import numpy as np
import pandas as pd

FREQ_ALIASES = {
    "D": "daily",
    "W": "weekly",
    "MS": "monthly",
    "QS": "quarterly",
    "AS": "yearly",
    "H": "hourly",
    "T": "minutely",
}


# ── Ingestion ─────────────────────────────────────────────────────────────────

def read_file(content: bytes, filename: str) -> pd.DataFrame:
    """Parse CSV or Excel bytes into a DataFrame."""
    if filename.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(io.BytesIO(content))
    return pd.read_csv(io.BytesIO(content))


# ── Datetime parsing ──────────────────────────────────────────────────────────

def parse_datetime_column(df: pd.DataFrame, date_col: str) -> pd.DataFrame:
    """Convert date_col to datetime and sort ascending."""
    df = df.copy()
    df[date_col] = pd.to_datetime(df[date_col])
    df = df.sort_values(date_col).reset_index(drop=True)
    return df


# ── Frequency detection ───────────────────────────────────────────────────────

def detect_frequency(series: pd.Series) -> str:
    """
    Infer the dominant time-step of a datetime Series.
    Returns a pandas offset alias string (e.g. 'D', 'W', 'MS').
    """
    if not pd.api.types.is_datetime64_any_dtype(series):
        series = pd.to_datetime(series)

    inferred = pd.infer_freq(series)
    if inferred:
        # Normalise week alias variations
        if inferred.startswith("W"):
            return "W"
        return inferred

    # Fallback: median gap
    diffs = series.sort_values().diff().dropna()
    median_seconds = diffs.dt.total_seconds().median()

    thresholds = [
        (60, "T"),
        (3600, "H"),
        (86400, "D"),
        (7 * 86400, "W"),
        (31 * 86400, "MS"),
        (92 * 86400, "QS"),
        (366 * 86400, "AS"),
    ]
    for seconds, alias in thresholds:
        if median_seconds <= seconds:
            return alias
    return "AS"


def frequency_human_name(alias: str) -> str:
    for key, name in FREQ_ALIASES.items():
        if alias.startswith(key):
            return name
    return alias


# ── Imputation ────────────────────────────────────────────────────────────────

ImputeStrategy = Literal["ffill", "linear", "zero"]


def impute(series: pd.Series, strategy: ImputeStrategy = "linear") -> pd.Series:
    """Fill NaN values using the chosen strategy."""
    if strategy == "ffill":
        return series.ffill().bfill()
    if strategy == "linear":
        return series.interpolate(method="linear", limit_direction="both")
    if strategy == "zero":
        return series.fillna(0.0)
    raise ValueError(f"Unknown imputation strategy: {strategy}")


# ── Min-length guard ──────────────────────────────────────────────────────────

MIN_SERIES_LENGTH = 12


def validate_series_length(series: pd.Series, min_length: int = MIN_SERIES_LENGTH) -> None:
    """Raise ValueError if the series is too short for meaningful CV."""
    if len(series.dropna()) < min_length:
        raise ValueError(
            f"Series has only {len(series.dropna())} non-null observations; "
            f"minimum required is {min_length}."
        )


# ── Data quality report ───────────────────────────────────────────────────────

def data_quality_report(df: pd.DataFrame, date_col: str, value_col: str) -> dict:
    """Return a quality summary for a single time series column."""
    values = df[value_col]
    dates = pd.to_datetime(df[date_col])

    n_total = len(df)
    n_missing = int(values.isna().sum())
    n_duplicates = int(dates.duplicated().sum())

    # Gap detection
    sorted_dates = dates.sort_values().reset_index(drop=True)
    freq = detect_frequency(sorted_dates)
    expected = pd.date_range(sorted_dates.iloc[0], sorted_dates.iloc[-1], freq=freq)
    n_gaps = int(len(expected) - len(sorted_dates))

    # Outliers via IQR
    q1, q3 = values.quantile(0.25), values.quantile(0.75)
    iqr = q3 - q1
    n_outliers = int(((values < q1 - 1.5 * iqr) | (values > q3 + 1.5 * iqr)).sum())

    return {
        "n_observations": n_total,
        "missing_pct": round(n_missing / n_total * 100, 2) if n_total else 0,
        "n_duplicates": n_duplicates,
        "n_gaps": n_gaps,
        "n_outliers": n_outliers,
        "detected_frequency": freq,
        "frequency_name": frequency_human_name(freq),
    }


# ── Full pipeline ─────────────────────────────────────────────────────────────

def prepare_series(
    df: pd.DataFrame,
    date_col: str,
    value_col: str,
    impute_strategy: ImputeStrategy = "linear",
) -> tuple[pd.Series, pd.Series, str]:
    """
    Full prep pipeline.
    Returns (dates, values, detected_freq).
    """
    df = parse_datetime_column(df, date_col)
    validate_series_length(df[value_col])
    freq = detect_frequency(df[date_col])
    df[value_col] = impute(df[value_col], impute_strategy)
    return df[date_col], df[value_col], freq
