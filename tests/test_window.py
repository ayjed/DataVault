"""Tests for tumbling and sliding windows."""

from __future__ import annotations

import pytest

from datavault.window import session_window, sliding_window, tumbling_window, window_aggregate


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
    assert list(sliding_window(rows, 2, step=2)) == [
        [{"i": 0}, {"i": 1}],
        [{"i": 2}, {"i": 3}],
    ]
    assert list(window_aggregate([[{"v": "x"}]], field="v", op="mean")) == [0.0]
    assert list(session_window([], timestamp_field="ts", gap=5)) == []
    assert list(session_window([{"ts": None}, {"ts": 1}], timestamp_field="ts", gap=5)) == [
        [{"ts": None}, {"ts": 1}]
    ]

    with pytest.raises(ValueError, match="size"):
        list(tumbling_window(rows, 0))
    with pytest.raises(ValueError, match="size and step"):
        list(sliding_window(rows, 2, step=0))
    for bad_gap in (-1, float("nan"), float("inf"), True):
        with pytest.raises(ValueError, match="gap"):
            list(session_window([], timestamp_field="ts", gap=bad_gap))
