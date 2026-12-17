"""Tests for schema inference."""

from __future__ import annotations

from datavault.infer import infer_schema


def test_infer_schema_types_required_and_nullable() -> None:
    rows = [
        {"id": 1, "score": 10, "tag": "a", "active": True},
        {"id": 2, "score": 12.5, "tag": None},
    ]
    schema = infer_schema(rows, name="Users")
    assert schema.name == "Users"
    assert schema.fields["id"].python_type is int
    assert schema.fields["id"].required is True
    assert schema.fields["score"].python_type is float
    assert schema.fields["tag"].nullable is True
    assert schema.fields["active"].python_type is bool
    assert schema.fields["active"].required is False
