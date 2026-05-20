"""
Unit tests for all 5 forecasting models.
Tests are intentionally lightweight (small series, small horizon)
to keep CI fast. Correctness of the underlying libraries is assumed.
"""

import numpy as np
import pytest

from models.baseline import NaiveForecast, SeasonalNaiveForecast
from models.arima import ARIMAModel
from models.ets import ETSModel
from models.lightgbm_model import LightGBMModel

HORIZON = 5
MIN_N = 30  # minimum training length for these tests


@pytest.fixture
def y_train():
    np.random.seed(42)
    return np.linspace(100, 120, 50) + np.random.normal(0, 1, 50)


# ── Baseline ──────────────────────────────────────────────────────────────────

class TestNaiveForecast:
    def test_output_length(self, y_train):
        m = NaiveForecast().fit(y_train)
        result = m.predict(HORIZON)
        assert len(result["forecast"]) == HORIZON

    def test_all_equal_to_last_value(self, y_train):
        m = NaiveForecast().fit(y_train)
        result = m.predict(HORIZON)
        assert all(v == pytest.approx(float(y_train[-1])) for v in result["forecast"])

    def test_no_nans(self, y_train):
        m = NaiveForecast().fit(y_train)
        result = m.predict(HORIZON)
        assert all(np.isfinite(v) for v in result["forecast"])


class TestSeasonalNaiveForecast:
    def test_output_length(self, y_train):
        m = SeasonalNaiveForecast(season_length=7).fit(y_train)
        result = m.predict(HORIZON)
        assert len(result["forecast"]) == HORIZON

    def test_no_nans(self, y_train):
        m = SeasonalNaiveForecast(season_length=7).fit(y_train)
        result = m.predict(HORIZON)
        assert all(np.isfinite(v) for v in result["forecast"])

    def test_fallback_when_series_shorter_than_season(self):
        y_short = np.array([1.0, 2.0, 3.0])
        m = SeasonalNaiveForecast(season_length=12).fit(y_short)
        result = m.predict(3)
        assert len(result["forecast"]) == 3


# ── AutoARIMA ─────────────────────────────────────────────────────────────────

class TestARIMAModel:
    def test_output_length(self, y_train):
        m = ARIMAModel(season_length=1).fit(y_train)
        result = m.predict(HORIZON)
        assert len(result["forecast"]) == HORIZON

    def test_no_nans(self, y_train):
        m = ARIMAModel(season_length=1).fit(y_train)
        result = m.predict(HORIZON)
        assert all(np.isfinite(v) for v in result["forecast"])

    def test_has_confidence_intervals(self, y_train):
        m = ARIMAModel(season_length=1).fit(y_train)
        result = m.predict(HORIZON)
        assert "lower" in result and "upper" in result

    def test_adf_diagnostic_present(self, y_train):
        m = ARIMAModel(season_length=1).fit(y_train)
        assert "adf" in m.diagnostics
        assert "p_value" in m.diagnostics["adf"]


# ── AutoETS ───────────────────────────────────────────────────────────────────

class TestETSModel:
    def test_output_length(self, y_train):
        m = ETSModel(season_length=1).fit(y_train)
        result = m.predict(HORIZON)
        assert len(result["forecast"]) == HORIZON

    def test_no_nans(self, y_train):
        m = ETSModel(season_length=1).fit(y_train)
        result = m.predict(HORIZON)
        assert all(np.isfinite(v) for v in result["forecast"])

    def test_has_confidence_intervals(self, y_train):
        m = ETSModel(season_length=1).fit(y_train)
        result = m.predict(HORIZON)
        assert "lower" in result and "upper" in result


# ── LightGBM ──────────────────────────────────────────────────────────────────

class TestLightGBMModel:
    def test_output_length(self, y_train):
        m = LightGBMModel(max_lag=5, roll_window=3).fit(y_train)
        result = m.predict(HORIZON)
        assert len(result["forecast"]) == HORIZON

    def test_no_nans(self, y_train):
        m = LightGBMModel(max_lag=5, roll_window=3).fit(y_train)
        result = m.predict(HORIZON)
        assert all(np.isfinite(v) for v in result["forecast"])

    def test_has_confidence_intervals(self, y_train):
        m = LightGBMModel(max_lag=5, roll_window=3).fit(y_train)
        result = m.predict(HORIZON)
        assert "lower" in result and "upper" in result

    def test_feature_importance_populated(self, y_train):
        m = LightGBMModel(max_lag=5, roll_window=3).fit(y_train)
        assert len(m.feature_importance) > 0
        assert "feature" in m.feature_importance[0]
        assert "importance" in m.feature_importance[0]
