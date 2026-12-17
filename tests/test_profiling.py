"""Tests for streaming data profiling."""

from __future__ import annotations

from datavault.profiling import profile_records


def test_profile_records_numeric_and_nulls() -> None:
    rows = [
        {"id": 1, "score": 10.0, "tag": "a"},
        {"id": 2, "score": 20.0, "tag": None},
        {"id": 3, "score": 30.0, "tag": "a"},
    ]
    profile = profile_records(rows)
    assert profile.row_count == 3

    score = profile.fields["score"]
    assert score.non_null_count == 3
    assert score.min_value == 10.0
    assert score.max_value == 30.0
    assert score.numeric_mean == 20.0
    assert score.numeric_stddev is not None
    assert round(score.numeric_stddev, 4) == 8.1650

    tag = profile.fields["tag"]
    assert tag.null_count == 1
    assert tag.distinct_count == 1
