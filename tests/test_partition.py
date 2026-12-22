"""Tests for dataset partitioning."""

from __future__ import annotations

import pytest

from datavault.partition import chunk_records, hash_partition, partition_by, round_robin_partition


def test_partition_by() -> None:
    rows = [{"env": "prod", "id": 1}, {"env": "dev", "id": 2}, {"env": "prod", "id": 3}]
    parts = partition_by(rows, key="env")
    assert list(parts.keys()) == ["prod", "dev"]
    assert [r["id"] for r in parts["prod"]] == [1, 3]
    assert list(chunk_records([{"id": 1}, {"id": 2}], 2)) == [({"id": 1}, {"id": 2})]

    with pytest.raises(ValueError, match="size"):
        list(chunk_records(rows, 0))
    with pytest.raises(ValueError, match="num_buckets"):
        round_robin_partition(rows, 0)
    with pytest.raises(ValueError, match="num_buckets"):
        hash_partition(rows, key="env", num_buckets=0)
