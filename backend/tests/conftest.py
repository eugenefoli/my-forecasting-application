"""
Shared fixtures for all backend tests.
Provides synthetic daily, weekly, and monthly time series.
"""

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def daily_series():
    """200 observations of a daily trend+seasonal series."""
    np.random.seed(42)
    n = 200
    t = np.arange(n)
    y = 100 + 0.3 * t + 10 * np.sin(2 * np.pi * t / 7) + np.random.normal(0, 2, n)
    ds = pd.date_range("2022-01-01", periods=n, freq="D")
    return pd.Series(y, index=ds, name="value")


@pytest.fixture
def weekly_series():
    """104 observations of a weekly series (2 years)."""
    np.random.seed(7)
    n = 104
    t = np.arange(n)
    y = 500 + 0.5 * t + 20 * np.sin(2 * np.pi * t / 52) + np.random.normal(0, 5, n)
    ds = pd.date_range("2021-01-04", periods=n, freq="W")
    return pd.Series(y, index=ds, name="value")


@pytest.fixture
def monthly_series():
    """60 observations of a monthly series (5 years)."""
    np.random.seed(99)
    n = 60
    t = np.arange(n)
    y = 1000 + 2 * t + 50 * np.sin(2 * np.pi * t / 12) + np.random.normal(0, 10, n)
    ds = pd.date_range("2019-01-01", periods=n, freq="MS")
    return pd.Series(y, index=ds, name="value")


@pytest.fixture
def series_with_missing(daily_series):
    """Daily series with 10% NaN values."""
    s = daily_series.copy().astype(float)
    np.random.seed(0)
    missing_idx = np.random.choice(len(s), size=int(len(s) * 0.10), replace=False)
    s.iloc[missing_idx] = np.nan
    return s


@pytest.fixture
def multicolumn_df(daily_series):
    """DataFrame with a date column and two value columns."""
    df = pd.DataFrame({
        "date": daily_series.index,
        "sales": daily_series.values,
        "units": daily_series.values * 0.5 + np.random.normal(0, 1, len(daily_series)),
    })
    return df
