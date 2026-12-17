from __future__ import annotations

import pytest

from datavault.summary import compare_summaries, pearson_correlation, summarize_dataset


def test_pearson_correlation_and_compare_summaries() -> None:
    rows = [{"x": 1, "y": 2}, {"x": 2, "y": 4}, {"x": 3, "y": 6}, {"x": 4, "y": 8}]
    assert pearson_correlation(rows, field_x="x", field_y="y") == pytest.approx(1.0)
    assert pearson_correlation([{"x": 1, "y": 2}], field_x="x", field_y="y") is None

    s1 = summarize_dataset([{"id": 1, "a": "x"}])
    s2 = summarize_dataset([{"id": 1, "b": "y"}, {"id": 2, "b": "z"}])
    diff = compare_summaries(s1, s2)
    assert diff["row_count_delta"] == 1
    assert diff["added_fields"] == ["b"]
    assert diff["removed_fields"] == ["a"]
    assert diff["common_fields"] == ["id"]
