"""Tests for streaming joins and bounded lookup indexes."""

from __future__ import annotations

import pytest

from datavault.joins import LookupIndex, stream_join


def test_lookup_index_and_inner_join() -> None:
    users = [
        {"id": 1, "name": "Alice"},
        {"id": 2, "name": "Bob"},
    ]
    orders = (r for r in [{"id": 1, "total": 50}, {"id": 1, "total": 25}, {"id": 3, "total": 10}])

    idx = LookupIndex(users, on="id")
    assert len(idx) == 2
    assert len(idx.lookup(1)) == 1

    joined = list(stream_join(orders, idx, on="id", how="inner"))
    assert joined == [
        {"id": 1, "total": 50, "name": "Alice"},
        {"id": 1, "total": 25, "name": "Alice"},
    ]


def test_left_join_and_collision_prefix() -> None:
    left = [{"id": 1, "name": "Order1"}, {"id": 2, "name": "Order2"}]
    right = [{"id": 1, "name": "Alice"}]

    joined = list(stream_join(left, right, on="id", how="left", right_prefix="user_"))
    assert joined == [
        {"id": 1, "name": "Order1", "user_name": "Alice"},
        {"id": 2, "name": "Order2"},
    ]


def test_lookup_index_max_entries_guard() -> None:
    with pytest.raises(ValueError, match="max_entries"):
        LookupIndex([{"id": 1}, {"id": 2}, {"id": 3}], on="id", max_entries=2)


def test_stream_join_invalid_how() -> None:
    with pytest.raises(ValueError, match="unsupported join mode"):
        list(stream_join([], [], on="id", how="outer"))
