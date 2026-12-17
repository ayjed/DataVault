"""Tests for dataset partitioning."""

from __future__ import annotations

from datavault.partition import partition_by


def test_partition_by() -> None:
    rows = [{"env": "prod", "id": 1}, {"env": "dev", "id": 2}, {"env": "prod", "id": 3}]
    parts = partition_by(rows, key="env")
    assert list(parts.keys()) == ["prod", "dev"]
    assert [r["id"] for r in parts["prod"]] == [1, 3]
