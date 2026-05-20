"""
LightGBM time-series model.
Features: lags (1..max_lag), rolling mean & std (window=7), time index.
Returns point forecasts + empirical confidence intervals via prediction quantiles.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.preprocessing import StandardScaler


def _make_features(y: np.ndarray, max_lag: int, roll_window: int) -> pd.DataFrame:
    s = pd.Series(y, name="y")
    feats: dict[str, pd.Series] = {}
    for lag in range(1, max_lag + 1):
        feats[f"lag_{lag}"] = s.shift(lag)
    feats["roll_mean"] = s.shift(1).rolling(roll_window).mean()
    feats["roll_std"] = s.shift(1).rolling(roll_window).std()
    feats["time_idx"] = np.arange(len(y))
    df = pd.DataFrame(feats)
    return df


class LightGBMModel:
    name = "LightGBM"

    def __init__(
        self,
        max_lag: int = 14,
        roll_window: int = 7,
        n_estimators: int = 200,
        learning_rate: float = 0.05,
    ) -> None:
        self.max_lag = max_lag
        self.roll_window = roll_window
        self.n_estimators = n_estimators
        self.learning_rate = learning_rate
        self._models: dict[str, lgb.LGBMRegressor] = {}
        self._y_train: np.ndarray | None = None
        self.feature_importance: list[dict] = []

    def fit(self, y: np.ndarray) -> "LightGBMModel":
        self._y_train = y.astype(float)
        feat_df = _make_features(self._y_train, self.max_lag, self.roll_window)
        valid_mask = feat_df.notna().all(axis=1)
        X = feat_df[valid_mask].values
        target = self._y_train[valid_mask]

        for alpha in [0.5, 0.025, 0.975]:  # median, lower, upper
            m = lgb.LGBMRegressor(
                objective="quantile",
                alpha=alpha,
                n_estimators=self.n_estimators,
                learning_rate=self.learning_rate,
                verbosity=-1,
            )
            m.fit(X, target)
            self._models[str(alpha)] = m

        # Feature importance from median model
        median_model = self._models["0.5"]
        feat_names = feat_df.columns.tolist()
        importances = median_model.feature_importances_
        self.feature_importance = sorted(
            [{"feature": f, "importance": int(i)} for f, i in zip(feat_names, importances)],
            key=lambda x: x["importance"],
            reverse=True,
        )
        return self

    def predict(self, h: int) -> dict:
        """Recursive multi-step forecast."""
        results: dict[str, list[float]] = {"0.5": [], "0.025": [], "0.975": []}
        history = list(self._y_train)
        base_time_idx = len(history)

        for step in range(h):
            row_series = pd.Series(history, name="y")
            row: dict[str, float] = {}
            for lag in range(1, self.max_lag + 1):
                row[f"lag_{lag}"] = history[-lag] if len(history) >= lag else np.nan
            roll_vals = history[-self.roll_window:] if len(history) >= self.roll_window else history
            roll_arr = np.array(roll_vals, dtype=float)
            row["roll_mean"] = float(np.mean(roll_arr))
            row["roll_std"] = float(np.std(roll_arr)) if len(roll_arr) > 1 else 0.0
            row["time_idx"] = float(base_time_idx + step)

            X_row = np.array([[row[c] for c in [f"lag_{l}" for l in range(1, self.max_lag + 1)]
                               + ["roll_mean", "roll_std", "time_idx"]]])

            for alpha_key, model in self._models.items():
                pred = float(model.predict(X_row)[0])
                results[alpha_key].append(pred)

            history.append(results["0.5"][-1])

        return {
            "forecast": results["0.5"],
            "lower": results["0.025"],
            "upper": results["0.975"],
            "feature_importance": self.feature_importance,
        }
