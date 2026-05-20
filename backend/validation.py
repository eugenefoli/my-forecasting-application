"""
Backtesting / cross-validation strategies for time series.

Two strategies (user-selectable in UI):
  1. Expanding window CV  — training window grows with each fold
  2. Walk-forward         — training window is a fixed rolling size

Both yield (train_indices, val_indices) pairs.
"""

from __future__ import annotations

from typing import Generator, Literal

import numpy as np

Strategy = Literal["expanding", "walk_forward"]


def expanding_window_splits(
    n: int,
    n_windows: int,
    horizon: int,
    min_train_size: int | None = None,
) -> Generator[tuple[np.ndarray, np.ndarray], None, None]:
    """
    Produce (train_idx, val_idx) pairs with a growing training window.

    Parameters
    ----------
    n           : total number of observations
    n_windows   : number of CV folds
    horizon     : validation window size (= forecast horizon)
    min_train_size : smallest allowed training set; defaults to n - n_windows * horizon
    """
    if min_train_size is None:
        min_train_size = n - n_windows * horizon
    if min_train_size < 2:
        raise ValueError(f"Not enough data for {n_windows} folds with horizon {horizon}.")

    for i in range(n_windows):
        train_end = min_train_size + i * horizon
        val_end = train_end + horizon
        if val_end > n:
            break
        yield np.arange(0, train_end), np.arange(train_end, val_end)


def walk_forward_splits(
    n: int,
    n_windows: int,
    horizon: int,
    train_size: int | None = None,
) -> Generator[tuple[np.ndarray, np.ndarray], None, None]:
    """
    Produce (train_idx, val_idx) pairs with a fixed-size rolling training window.

    Parameters
    ----------
    n          : total number of observations
    n_windows  : number of folds
    horizon    : validation window size
    train_size : fixed training window length; defaults to n - n_windows * horizon
    """
    if train_size is None:
        train_size = n - n_windows * horizon
    if train_size < 2:
        raise ValueError(f"Not enough data for {n_windows} folds with horizon {horizon}.")

    for i in range(n_windows):
        train_start = i * horizon
        train_end = train_start + train_size
        val_end = train_end + horizon
        if val_end > n:
            break
        yield np.arange(train_start, train_end), np.arange(train_end, val_end)


def get_splits(
    n: int,
    strategy: Strategy,
    n_windows: int,
    horizon: int,
    train_size: int | None = None,
) -> list[tuple[np.ndarray, np.ndarray]]:
    """Convenience wrapper — returns list of (train_idx, val_idx) tuples."""
    if strategy == "expanding":
        return list(expanding_window_splits(n, n_windows, horizon))
    elif strategy == "walk_forward":
        return list(walk_forward_splits(n, n_windows, horizon, train_size))
    raise ValueError(f"Unknown strategy: {strategy!r}")
