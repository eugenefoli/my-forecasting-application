"""
AutoETS (Holt-Winters) model wrapper using StatsForecast.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from statsforecast import StatsForecast
from statsforecast.models import AutoETS as _AutoETS


class ETSModel:
    name = "AutoETS"

    def __init__(self, season_length: int = 1) -> None:
        self.season_length = season_length
        self._sf: StatsForecast | None = None

    def fit(self, y: np.ndarray) -> "ETSModel":
        ds_col = pd.date_range("2000-01-01", periods=len(y), freq="D")
        train_df = pd.DataFrame({
            "unique_id": ["series_1"] * len(y),
            "ds": ds_col,
            "y": y,
        })
        self._sf = StatsForecast(
            models=[_AutoETS(season_length=self.season_length)],
            freq="D",
            n_jobs=1,
        )
        self._sf.fit(train_df)
        return self

    def predict(self, h: int, level: list[int] | None = None) -> dict:
        level = level or [95]
        forecast_df = self._sf.predict(h=h, level=level)

        col = "AutoETS"
        point = forecast_df[col].values.tolist()
        lo_col = f"{col}-lo-{level[0]}"
        hi_col = f"{col}-hi-{level[0]}"
        lower = forecast_df[lo_col].values.tolist() if lo_col in forecast_df else point
        upper = forecast_df[hi_col].values.tolist() if hi_col in forecast_df else point

        return {"forecast": point, "lower": lower, "upper": upper}
