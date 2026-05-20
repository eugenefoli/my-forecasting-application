"""
Parallel forecasting orchestrator.

Flow per series:
  1. Build CV splits
  2. For each model × split: fit on train, predict on val, compute metrics
  3. Average metrics across splits → per-model CV score
  4. Select best model by lowest mean MAPE
  5. Refit best model on full data → produce final forecast
  6. Also produce ensemble forecast (inverse-MAPE weighted)

All models for a single series run in a ThreadPoolExecutor (I/O-safe).
Multiple series run in a ProcessPoolExecutor for true CPU parallelism.
"""

from __future__ import annotations

import concurrent.futures
import traceback
from typing import Any

import numpy as np
import pandas as pd

from metrics import compute_all, select_best_model
from validation import get_splits, Strategy
from models.baseline import NaiveForecast, SeasonalNaiveForecast, get_season_length
from models.arima import ARIMAModel
from models.ets import ETSModel
from models.prophet_model import ProphetModel
from models.lightgbm_model import LightGBMModel


# ── Model registry ─────────────────────────────────────────────────────────────

def _build_models(freq: str, phase: str = "mvp") -> list:
    """
    mvp  → Baseline + AutoARIMA only
    full → all 5 models
    """
    season = get_season_length(freq)
    models = [
        NaiveForecast(),
        SeasonalNaiveForecast(season_length=season),
        ARIMAModel(season_length=season),
    ]
    if phase == "full":
        models += [
            ETSModel(season_length=season),
            ProphetModel(freq=freq),
            LightGBMModel(),
        ]
    return models


# ── Per-model CV evaluation ────────────────────────────────────────────────────

def _evaluate_model(
    model,
    y: np.ndarray,
    splits: list[tuple[np.ndarray, np.ndarray]],
    h: int,
    ds: pd.Series | None = None,
) -> dict[str, Any]:
    """
    Run cross-validation for one model.
    Returns {"name": str, "cv_metrics": {...}, "error": str | None}
    """
    all_metrics: list[dict] = []
    try:
        for train_idx, val_idx in splits:
            y_train = y[train_idx]
            y_val = y[val_idx]

            if isinstance(model, ProphetModel) and ds is not None:
                model.fit(y_train, ds.iloc[train_idx])
            else:
                model.fit(y_train)

            result = model.predict(h=len(val_idx))
            preds = np.array(result["forecast"])
            all_metrics.append(compute_all(y_val, preds))

        avg_metrics = {
            k: float(np.mean([m[k] for m in all_metrics]))
            for k in ["mae", "rmse", "mape"]
        }
        return {"name": model.name, "cv_metrics": avg_metrics, "error": None}
    except Exception as exc:
        return {"name": model.name, "cv_metrics": None, "error": traceback.format_exc(limit=3)}


# ── Full refit + final forecast ────────────────────────────────────────────────

def _final_forecast(
    model,
    y: np.ndarray,
    h: int,
    ds: pd.Series | None = None,
) -> dict[str, Any]:
    if isinstance(model, ProphetModel) and ds is not None:
        model.fit(y, ds)
    else:
        model.fit(y)
    return model.predict(h=h)


# ── Ensemble ──────────────────────────────────────────────────────────────────

def _build_ensemble(
    model_forecasts: dict[str, dict],
    model_mapes: dict[str, float],
) -> dict[str, list[float]]:
    """Inverse-MAPE weighted ensemble of available point forecasts."""
    weights = {
        name: 1.0 / (mape + 1e-8)
        for name, mape in model_mapes.items()
        if name in model_forecasts and model_forecasts[name].get("forecast")
    }
    total = sum(weights.values())
    if total == 0:
        return {}

    h = len(next(iter(model_forecasts.values()))["forecast"])
    ensemble_fc = np.zeros(h)
    ensemble_lo = np.zeros(h)
    ensemble_hi = np.zeros(h)

    for name, w in weights.items():
        fc = np.array(model_forecasts[name]["forecast"])
        lo = np.array(model_forecasts[name].get("lower", fc))
        hi = np.array(model_forecasts[name].get("upper", fc))
        norm_w = w / total
        ensemble_fc += norm_w * fc
        ensemble_lo += norm_w * lo
        ensemble_hi += norm_w * hi

    return {
        "forecast": ensemble_fc.tolist(),
        "lower": ensemble_lo.tolist(),
        "upper": ensemble_hi.tolist(),
    }


# ── Per-series entry point ─────────────────────────────────────────────────────

def run_series(
    series_id: str,
    y: np.ndarray,
    h: int,
    freq: str,
    strategy: Strategy = "expanding",
    n_windows: int = 3,
    phase: str = "full",
    ds: pd.Series | None = None,
) -> dict[str, Any]:
    """
    Full pipeline for one time series.
    Returns a result dict safe for JSON serialisation.
    """
    splits = get_splits(len(y), strategy=strategy, n_windows=n_windows, horizon=h)

    models = _build_models(freq, phase)

    # CV evaluation — threaded (models are independent)
    with concurrent.futures.ThreadPoolExecutor() as executor:
        futures = {
            executor.submit(_evaluate_model, m, y, splits, h, ds): m
            for m in models
        }
        cv_results = [f.result() for f in concurrent.futures.as_completed(futures)]

    # Filter models that ran without error
    valid_cv = {r["name"]: r["cv_metrics"] for r in cv_results if r["cv_metrics"] is not None}
    failed_models = [r for r in cv_results if r["error"]]

    if not valid_cv:
        return {
            "series_id": series_id,
            "status": "failed",
            "error": "All models failed during CV.",
            "failed_models": [{"name": r["name"], "error": r["error"]} for r in failed_models],
        }

    best_model_name = select_best_model(valid_cv)

    # Refit all valid models on full data for final forecasts
    final_forecasts: dict[str, dict] = {}
    for m in models:
        if m.name in valid_cv:
            try:
                final_forecasts[m.name] = _final_forecast(m, y, h, ds)
            except Exception:
                pass

    ensemble = _build_ensemble(
        final_forecasts,
        {name: metrics["mape"] for name, metrics in valid_cv.items()},
    )

    return {
        "series_id": series_id,
        "status": "success",
        "best_model": best_model_name,
        "cv_results": cv_results,
        "final_forecasts": final_forecasts,
        "ensemble": ensemble,
        "failed_models": [{"name": r["name"], "error": r["error"]} for r in failed_models],
    }


# ── Multi-series parallel entry point ─────────────────────────────────────────

def run_all_series(
    series_map: dict[str, dict],
    h: int,
    freq: str,
    strategy: Strategy = "expanding",
    n_windows: int = 3,
    phase: str = "full",
) -> list[dict[str, Any]]:
    """
    Run forecasts for all series in parallel using ProcessPoolExecutor.

    series_map: {series_id: {"y": np.ndarray, "ds": pd.Series | None}}
    """
    results = []
    with concurrent.futures.ProcessPoolExecutor() as executor:
        futures = {
            executor.submit(
                run_series,
                sid,
                info["y"],
                h,
                freq,
                strategy,
                n_windows,
                phase,
                info.get("ds"),
            ): sid
            for sid, info in series_map.items()
        }
        for future in concurrent.futures.as_completed(futures):
            try:
                results.append(future.result())
            except Exception as exc:
                sid = futures[future]
                results.append({
                    "series_id": sid,
                    "status": "failed",
                    "error": str(exc),
                })
    return results
