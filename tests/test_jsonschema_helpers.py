from __future__ import annotations

from datavault.jsonschema import validate_json_schema, validate_json_schema_flag


def test_validate_json_schema_helpers() -> None:
    doc = {
        "type": "object",
        "properties": {"id": {"type": "integer"}, "name": {"type": "string"}},
        "required": ["id", "name"],
    }
    assert validate_json_schema(doc, {"id": 1, "name": "ok"}) == ()
    assert validate_json_schema_flag(doc, {"id": 1, "name": "ok"}) == {"valid": True}
    assert validate_json_schema_flag(doc, {"id": "bad"}) == {"valid": False}
