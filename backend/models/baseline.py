"""
Baseline forecasting models:
  - NaiveForecast: repeats the last observed value
  - SeasonalNaiveForecast: repeats the last full seasonal cycle
Both return forecasts + naive confidence intervals.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


class NaiveForecast:
    """Forecast = last observed value repeated for h steps."""

    name = "Naive"

    def __init__(self) -> None:
        self._last_value: float | None = None

    def fit(self, y: np.ndarray) -> "NaiveForecast":
        self._last_value = float(y[-1])
        return self

    def predict(self, h: int) -> dict:
        forecast = np.full(h, self._last_value)
        # Simple ±1.96 * residual std as CI placeholder (requires fitted residuals)
        return {
            "forecast": forecast.tolist(),
            "lower": forecast.tolist(),
            "upper": forecast.tolist(),
        }


class SeasonalNaiveForecast:
    """
    Forecast = value from m steps back (last season).
    Falls back to NaiveForecast when len(y) < m.
    """

    name = "SeasonalNaive"

    def __init__(self, season_length: int = 12) -> None:
        self.season_length = season_length
        self._season: np.ndarray | None = None
        self._fallback: NaiveForecast | None = None

    def fit(self, y: np.ndarray) -> "SeasonalNaiveForecast":
        if len(y) >= self.season_length:
            self._season = y[-self.season_length :]
        else:
            self._fallback = NaiveForecast().fit(y)
        return self

    def predict(self, h: int) -> dict:
        if self._fallback:
            return self._fallback.predict(h)
        forecast = np.array([self._season[i % self.season_length] for i in range(h)])
        return {
            "forecast": forecast.tolist(),
            "lower": forecast.tolist(),
            "upper": forecast.tolist(),
        }


FREQ_TO_SEASON: dict[str, int] = {
    "D": 7,
    "W": 52,
    "MS": 12,
    "QS": 4,
    "AS": 1,
    "H": 24,
    "T": 60,
}


def get_season_length(freq: str) -> int:
    for key, val in FREQ_TO_SEASON.items():
        if freq.startswith(key):
            return val
    return 1
