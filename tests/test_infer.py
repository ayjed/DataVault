"""Tests for schema inference."""

from __future__ import annotations

from datavault.infer import infer_schema, infer_schema_with_constraints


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

    # Empty, sample_size cap, list/dict/mixed/all-null types
    assert infer_schema([], name="Empty").fields == {}
    assert infer_schema_with_constraints([], name="Empty").fields == {}
    capped = infer_schema([{"a": 1}, {"b": 2}], sample_size=1)
    assert list(capped.fields) == ["a"]
    capped_c = infer_schema_with_constraints([{"a": 1}, {"b": 2}], sample_size=1)
    assert list(capped_c.fields) == ["a"]

    rich = infer_schema(
        [
            {"empty": None, "tags": ["x"], "meta": {"k": 1}, "mixed": 1},
            {"empty": None, "tags": ["y"], "meta": {"k": 2}, "mixed": "two"},
        ]
    )
    assert rich.fields["empty"].python_type is str
    assert rich.fields["tags"].python_type is list
    assert rich.fields["meta"].python_type is dict
    assert rich.fields["mixed"].python_type is str
