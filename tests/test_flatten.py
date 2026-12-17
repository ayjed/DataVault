"""Tests for flatten_record and unflatten_record."""

from __future__ import annotations

from datavault.flatten import flatten_record, unflatten_record


def test_flatten_and_unflatten_roundtrip() -> None:
    nested = {"user": {"id": 1, "profile": {"name": "Alice"}}, "active": True}
    flat = flatten_record(nested)
    assert flat == {"user.id": 1, "user.profile.name": "Alice", "active": True}
    assert unflatten_record(flat) == nested
