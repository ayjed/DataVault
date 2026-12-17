"""Additional coverage tests for datavault.schema."""

from __future__ import annotations

from datavault.schema import Field, Schema


def test_schema_first_error_mode() -> None:
    schema = Schema(
        {
            "id": Field(int, required=True),
            "name": Field(str, required=True),
        }
    )
    errors = schema.validate({"id": "bad", "name": 123}, first_error=True)
    assert len(errors) == 1
