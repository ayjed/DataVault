from __future__ import annotations

import pytest

from datavault.profiling import numeric_summary, top_k_values


def test_numeric_summary_and_top_k() -> None:
    rows = [{"x": 10}, {"x": 20}, {"x": 30}, {"x": 40}, {"x": 100}, {"x": None}]
    summary = numeric_summary(rows, field="x")
    assert summary.count == 5
    assert summary.min_value == 10.0
    assert summary.max_value == 100.0
    assert summary.median == 30.0
    assert summary.mean == pytest.approx(40.0)
    assert summary.p95 is not None and summary.p95 > 40.0

    empty = numeric_summary([], field="x")
    assert empty.count == 0
    assert empty.mean is None

    cats = [{"c": "a"}, {"c": "b"}, {"c": "a"}, {"c": None}, {"c": "c"}]
    assert top_k_values(cats, field="c", k=2) == (("a", 2), ("b", 1))
