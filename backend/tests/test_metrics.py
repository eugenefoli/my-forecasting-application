"""
Known-answer unit tests for metrics.
Every assertion uses manually pre-computed expected values.
"""

import numpy as np
import pytest
from metrics import mae, rmse, mape, compute_all, select_best_model


class TestMAE:
    def test_zero_error(self):
        y = np.array([1.0, 2.0, 3.0])
        assert mae(y, y) == pytest.approx(0.0)

    def test_known_value(self):
        actual = np.array([10.0, 20.0, 30.0])
        pred = np.array([12.0, 18.0, 33.0])
        # |−2| + |2| + |−3| = 7 → mean = 7/3 ≈ 2.333
        assert mae(actual, pred) == pytest.approx(7 / 3, rel=1e-5)

    def test_all_positive_errors(self):
        actual = np.array([5.0, 5.0, 5.0])
        pred = np.array([6.0, 7.0, 4.0])
        # |5-6| + |5-7| + |5-4| = 1+2+1 = 4 → mean = 4/3 ≈ 1.333
        assert mae(actual, pred) == pytest.approx(4 / 3, rel=1e-5)


class TestRMSE:
    def test_zero_error(self):
        y = np.array([1.0, 2.0, 3.0])
        assert rmse(y, y) == pytest.approx(0.0)

    def test_known_value(self):
        actual = np.array([10.0, 20.0, 30.0])
        pred = np.array([12.0, 18.0, 33.0])
        # errors: −2, 2, −3 → squared: 4, 4, 9 → mean = 17/3 → sqrt ≈ 2.380
        expected = np.sqrt(17 / 3)
        assert rmse(actual, pred) == pytest.approx(expected, rel=1e-5)

    def test_larger_errors_penalised_more(self):
        actual = np.array([10.0, 10.0])
        pred_small = np.array([11.0, 11.0])
        pred_large = np.array([10.0, 20.0])
        # rmse_small = 1.0, rmse_large = sqrt(50) > 1
        assert rmse(actual, pred_large) > rmse(actual, pred_small)


class TestMAPE:
    def test_zero_error(self):
        y = np.array([100.0, 200.0, 300.0])
        assert mape(y, y) == pytest.approx(0.0, abs=1e-6)

    def test_known_value(self):
        actual = np.array([100.0, 200.0])
        pred = np.array([110.0, 190.0])
        # |(100−110)/100| = 0.10, |(200−190)/200| = 0.05 → mean = 0.075 → 7.5%
        assert mape(actual, pred) == pytest.approx(7.5, rel=1e-3)

    def test_near_zero_denominator_does_not_raise(self):
        actual = np.array([0.0001, 100.0])
        pred = np.array([0.0002, 100.0])
        result = mape(actual, pred)
        assert np.isfinite(result)


class TestComputeAll:
    def test_returns_all_keys(self):
        y = np.array([1.0, 2.0, 3.0])
        result = compute_all(y, y)
        assert set(result.keys()) == {"mae", "rmse", "mape"}

    def test_perfect_forecast(self):
        y = np.array([10.0, 20.0, 30.0])
        result = compute_all(y, y)
        assert result["mae"] == pytest.approx(0.0)
        assert result["rmse"] == pytest.approx(0.0)
        assert result["mape"] == pytest.approx(0.0, abs=1e-5)


class TestSelectBestModel:
    def test_selects_lowest_mape(self):
        metrics = {
            "Naive": {"mae": 5.0, "rmse": 6.0, "mape": 10.0},
            "ARIMA": {"mae": 3.0, "rmse": 4.0, "mape": 5.0},
            "ETS":   {"mae": 4.0, "rmse": 5.0, "mape": 7.0},
        }
        assert select_best_model(metrics) == "ARIMA"

    def test_tie_broken_by_mae(self):
        metrics = {
            "ModelA": {"mae": 3.0, "rmse": 4.0, "mape": 5.0},
            "ModelB": {"mae": 2.0, "rmse": 3.0, "mape": 5.0},
        }
        assert select_best_model(metrics) == "ModelB"
