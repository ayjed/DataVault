"""Tests for relational foreign-key integrity validation."""

from __future__ import annotations

from datavault.relational import validate_foreign_keys


def test_validate_foreign_keys() -> None:
    parents = [{"id": 1}, {"id": 2}]
    children = [
        {"order_id": 10, "user_id": 1},
        {"order_id": 11, "user_id": None},
        {"order_id": 12, "user_id": 99},
    ]
    violations = validate_foreign_keys(children, parents, fk="user_id", pk="id")
    assert len(violations) == 1
    assert violations[0].row_index == 2
    assert violations[0].fk_value == (99,)
