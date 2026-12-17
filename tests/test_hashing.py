"""Tests for canonical record hashing."""

from __future__ import annotations

from datavault.hashing import record_hash


def test_record_hash_deterministic() -> None:
    a = {"b": 2, "a": 1}
    b = {"a": 1, "b": 2}
    assert record_hash(a) == record_hash(b)
    assert record_hash(a, fields=("a",)) != record_hash(a)
