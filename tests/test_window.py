"""Tests for tumbling and sliding windows."""

from __future__ import annotations

from datavault.window import sliding_window, tumbling_window


def test_tumbling_and_sliding_window() -> None:
    rows = [{"i": i} for i in range(5)]
    assert list(tumbling_window(rows, 2)) == [
        [{"i": 0}, {"i": 1}],
        [{"i": 2}, {"i": 3}],
        [{"i": 4}],
    ]
    assert list(sliding_window(rows, 3, step=1)) == [
        [{"i": 0}, {"i": 1}, {"i": 2}],
        [{"i": 1}, {"i": 2}, {"i": 3}],
        [{"i": 2}, {"i": 3}, {"i": 4}],
    ]
