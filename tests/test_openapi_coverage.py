"""Additional coverage tests for datavault.openapi."""

from __future__ import annotations

import pytest

from datavault.openapi import from_openapi_schema


def test_from_openapi_schema_and_dialect_rejection() -> None:
    doc = {
        "openapi": "3.1.0",
        "components": {
            "schemas": {
                "User": {
                    "type": "object",
                    "properties": {"id": {"type": "integer"}},
                    "required": ["id"],
                }
            }
        },
    }
    schema = from_openapi_schema(doc, "User")
    assert not schema.validate({"id": 1})
    assert schema.validate({"id": "bad"})

    with pytest.raises(ValueError):
        from_openapi_schema({"openapi": "2.0", "components": {"schemas": {"User": {}}}}, "User")
