"""Tests for CV validation split generators."""

import numpy as np
import pytest
from validation import expanding_window_splits, walk_forward_splits, get_splits


class TestExpandingWindow:
    def test_correct_number_of_folds(self):
        splits = list(expanding_window_splits(n=100, n_windows=5, horizon=10))
        assert len(splits) == 5

    def test_train_grows(self):
        splits = list(expanding_window_splits(n=100, n_windows=5, horizon=10))
        train_sizes = [len(tr) for tr, _ in splits]
        assert train_sizes == sorted(train_sizes), "Training sets should grow"

    def test_val_size_equals_horizon(self):
        splits = list(expanding_window_splits(n=100, n_windows=5, horizon=10))
        for _, val in splits:
            assert len(val) == 10

    def test_no_overlap_between_train_and_val(self):
        splits = list(expanding_window_splits(n=100, n_windows=5, horizon=10))
        for tr, val in splits:
            assert len(np.intersect1d(tr, val)) == 0

    def test_raises_when_not_enough_data(self):
        with pytest.raises(ValueError):
            list(expanding_window_splits(n=10, n_windows=10, horizon=5))


class TestWalkForward:
    def test_correct_number_of_folds(self):
        splits = list(walk_forward_splits(n=100, n_windows=5, horizon=10))
        assert len(splits) == 5

    def test_fixed_train_size(self):
        splits = list(walk_forward_splits(n=100, n_windows=5, horizon=10, train_size=40))
        for tr, _ in splits:
            assert len(tr) == 40

    def test_val_size_equals_horizon(self):
        splits = list(walk_forward_splits(n=100, n_windows=5, horizon=10))
        for _, val in splits:
            assert len(val) == 10

    def test_no_overlap_between_train_and_val(self):
        splits = list(walk_forward_splits(n=100, n_windows=5, horizon=10))
        for tr, val in splits:
            assert len(np.intersect1d(tr, val)) == 0

    def test_raises_when_not_enough_data(self):
        with pytest.raises(ValueError):
            list(walk_forward_splits(n=10, n_windows=10, horizon=5))


class TestGetSplits:
    def test_expanding_strategy(self):
        splits = get_splits(100, "expanding", n_windows=4, horizon=10)
        assert len(splits) == 4

    def test_walk_forward_strategy(self):
        splits = get_splits(100, "walk_forward", n_windows=4, horizon=10)
        assert len(splits) == 4

    def test_invalid_strategy(self):
        with pytest.raises(ValueError):
            get_splits(100, "unknown_strategy", n_windows=4, horizon=10)
