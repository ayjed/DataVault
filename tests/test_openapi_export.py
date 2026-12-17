from __future__ import annotations

from datavault.openapi import from_openapi_schema, to_openapi_schema
from datavault.schema import Field, Schema


def test_to_openapi_schema_roundtrip() -> None:
    schema = Schema({"id": Field(int), "name": Field(str)}, name="Item")
    doc = to_openapi_schema(schema, title="Items", version="2.0.0")
    assert doc["openapi"] == "3.1.0"
    restored = from_openapi_schema(doc, "Item")
    assert restored.validate({"id": 1, "name": "ok"}) == ()
