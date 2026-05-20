import numpy as np
import pandas as pd


def mae(actual: np.ndarray, predicted: np.ndarray) -> float:
    """Mean Absolute Error."""
    actual, predicted = np.asarray(actual, dtype=float), np.asarray(predicted, dtype=float)
    return float(np.mean(np.abs(actual - predicted)))


def rmse(actual: np.ndarray, predicted: np.ndarray) -> float:
    """Root Mean Squared Error."""
    actual, predicted = np.asarray(actual, dtype=float), np.asarray(predicted, dtype=float)
    return float(np.sqrt(np.mean((actual - predicted) ** 2)))


def mape(actual: np.ndarray, predicted: np.ndarray, epsilon: float = 1e-8) -> float:
    """
    Mean Absolute Percentage Error.
    Returns value as a percentage (e.g. 5.2 means 5.2%).
    Adds epsilon to denominator to avoid division-by-zero.
    """
    actual, predicted = np.asarray(actual, dtype=float), np.asarray(predicted, dtype=float)
    return float(np.mean(np.abs((actual - predicted) / (np.abs(actual) + epsilon))) * 100)


def compute_all(actual: np.ndarray, predicted: np.ndarray) -> dict[str, float]:
    """Return dict with MAE, RMSE, and MAPE for a single forecast."""
    return {
        "mae": mae(actual, predicted),
        "rmse": rmse(actual, predicted),
        "mape": mape(actual, predicted),
    }


def select_best_model(model_metrics: dict[str, dict[str, float]]) -> str:
    """
    Given {model_name: {mae, rmse, mape}} returns the name of the model
    with the lowest MAPE. Falls back to MAE if MAPE is identical.
    """
    return min(model_metrics, key=lambda m: (model_metrics[m]["mape"], model_metrics[m]["mae"]))
