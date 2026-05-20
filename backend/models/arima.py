"""
AutoARIMA model wrapper using StatsForecast.
Includes ADF stationarity check and Ljung-Box residual diagnostic.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from statsforecast import StatsForecast
from statsforecast.models import AutoARIMA as _AutoARIMA
from statsmodels.tsa.stattools import adfuller, acf
from scipy.stats import chi2


def adf_test(y: np.ndarray) -> dict:
    """Augmented Dickey-Fuller test for stationarity."""
    result = adfuller(y, autolag="AIC")
    return {
        "adf_statistic": float(result[0]),
        "p_value": float(result[1]),
        "is_stationary": result[1] < 0.05,
    }


def ljung_box_test(residuals: np.ndarray, lags: int = 10) -> dict:
    """Ljung-Box test for autocorrelation in residuals."""
    n = len(residuals)
    acf_vals = acf(residuals, nlags=lags, fft=True)[1:]
    q_stat = n * (n + 2) * np.sum((acf_vals ** 2) / (n - np.arange(1, lags + 1)))
    p_value = float(1 - chi2.cdf(q_stat, df=lags))
    return {
        "q_statistic": float(q_stat),
        "p_value": p_value,
        "no_autocorrelation": p_value > 0.05,
    }


class ARIMAModel:
    name = "AutoARIMA"

    def __init__(self, season_length: int = 1) -> None:
        self.season_length = season_length
        self._sf: StatsForecast | None = None
        self._fitted_df: pd.DataFrame | None = None
        self.diagnostics: dict = {}

    def fit(self, y: np.ndarray) -> "ARIMAModel":
        self.diagnostics["adf"] = adf_test(y)

        uid_col = pd.Series(["series_1"] * len(y), name="unique_id")
        ds_col = pd.date_range("2000-01-01", periods=len(y), freq="D")
        train_df = pd.DataFrame({"unique_id": uid_col, "ds": ds_col, "y": y})

        self._sf = StatsForecast(
            models=[_AutoARIMA(season_length=self.season_length)],
            freq="D",
            n_jobs=1,
        )
        self._sf.fit(train_df)
        self._train_y = y
        return self

    def predict(self, h: int, level: list[int] | None = None) -> dict:
        level = level or [95]
        forecast_df = self._sf.predict(h=h, level=level)

        col = "AutoARIMA"
        point = forecast_df[col].values.tolist()
        lo_col = f"{col}-lo-{level[0]}"
        hi_col = f"{col}-hi-{level[0]}"
        lower = forecast_df[lo_col].values.tolist() if lo_col in forecast_df else point
        upper = forecast_df[hi_col].values.tolist() if hi_col in forecast_df else point

        # Residual diagnostics on in-sample fitted values
        try:
            fitted = self._sf.forecast_fitted_values()
            residuals = self._train_y[-len(fitted):] - fitted[col].values
            self.diagnostics["ljung_box"] = ljung_box_test(residuals)
        except Exception:
            pass

        return {"forecast": point, "lower": lower, "upper": upper, "diagnostics": self.diagnostics}
