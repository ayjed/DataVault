from __future__ import annotations

import pytest

from datavault.window import tumbling_window, window_aggregate


def test_window_aggregate_ops() -> None:
    rows = [{"v": 10}, {"v": 20}, {"v": 30}, {"v": 40}]
    assert list(window_aggregate(tumbling_window(rows, 2), field="v", op="mean")) == [15.0, 35.0]
    assert list(window_aggregate(tumbling_window(rows, 2), field="v", op="sum")) == [30.0, 70.0]
    assert list(window_aggregate(tumbling_window(rows, 2), field="v", op="min")) == [10.0, 30.0]
    assert list(window_aggregate(tumbling_window(rows, 2), field="v", op="max")) == [20.0, 40.0]
    assert list(window_aggregate(tumbling_window(rows, 2), field="v", op="count")) == [2.0, 2.0]

    with pytest.raises(ValueError):
        list(window_aggregate(tumbling_window(rows, 2), field="v", op="median"))
