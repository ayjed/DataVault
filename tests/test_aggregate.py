"""Tests for streaming deduplication and group-by aggregation."""

from __future__ import annotations

import pytest

from datavault.aggregate import aggregate_records, deduplicate_records


def test_deduplicate_records() -> None:
    rows = [
        {"id": 1, "v": "a"},
        {"id": 2, "v": "b"},
        {"id": 1, "v": "c"},
    ]
    assert list(deduplicate_records(rows, keys=("id",))) == [
        {"id": 1, "v": "a"},
        {"id": 2, "v": "b"},
    ]
    with pytest.raises(ValueError, match="max_keys"):
        list(deduplicate_records(rows, keys=("id",), max_keys=1))


def test_aggregate_records() -> None:
    rows = [
        {"dept": "eng", "salary": 100},
        {"dept": "eng", "salary": 200},
        {"dept": "sales", "salary": 150},
    ]
    agg = aggregate_records(
        rows,
        group_by=("dept",),
        aggregations={
            "n": ("count", "salary"),
            "total": ("sum", "salary"),
            "avg_sal": ("avg", "salary"),
            "min_sal": ("min", "salary"),
            "max_sal": ("max", "salary"),
        },
    )
    assert agg == [
        {"dept": "eng", "n": 2, "total": 300, "avg_sal": 150.0, "min_sal": 100, "max_sal": 200},
        {"dept": "sales", "n": 1, "total": 150, "avg_sal": 150.0, "min_sal": 150, "max_sal": 150},
    ]
