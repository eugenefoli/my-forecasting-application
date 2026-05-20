"""
Prophet model wrapper.
Automatically adds holiday effects (US calendar).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

try:
    from prophet import Prophet as _Prophet
    PROPHET_AVAILABLE = True
except ImportError:
    PROPHET_AVAILABLE = False


class ProphetModel:
    name = "Prophet"

    def __init__(self, freq: str = "D", add_holidays: bool = True) -> None:
        if not PROPHET_AVAILABLE:
            raise ImportError("prophet is not installed. Run: pip install prophet")
        self.freq = freq
        self.add_holidays = add_holidays
        self._model: "_Prophet | None" = None
        self._last_ds: pd.Timestamp | None = None

    def fit(self, y: np.ndarray, ds: pd.Series | None = None) -> "ProphetModel":
        if ds is None:
            ds = pd.date_range("2000-01-01", periods=len(y), freq=self.freq)

        m = _Prophet(
            yearly_seasonality="auto",
            weekly_seasonality="auto",
            daily_seasonality=False,
            interval_width=0.95,
        )
        if self.add_holidays:
            m.add_country_holidays(country_name="US")

        train_df = pd.DataFrame({"ds": pd.to_datetime(ds), "y": y.astype(float)})
        m.fit(train_df)
        self._model = m
        self._last_ds = train_df["ds"].iloc[-1]
        return self

    def predict(self, h: int) -> dict:
        future = self._model.make_future_dataframe(periods=h, freq=self.freq, include_history=False)
        forecast_df = self._model.predict(future)

        return {
            "forecast": forecast_df["yhat"].tolist(),
            "lower": forecast_df["yhat_lower"].tolist(),
            "upper": forecast_df["yhat_upper"].tolist(),
        }
