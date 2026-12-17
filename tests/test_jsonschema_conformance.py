"""JSON Schema 2020-12 conformance fixtures and deterministic edge tests."""

from __future__ import annotations

import random
from typing import Any

import pytest

from datavault.jsonschema import from_json_schema as import_json_schema
from datavault.jsonschema import to_json_schema as export_json_schema

CONFORMANCE_FIXTURES: list[tuple[str, dict[str, Any], list[Any], list[Any]]] = [
    (
        "boolean_not_integer",
        {"type": "integer"},
        [0, 1, -42],
        [True, False, 1.5, "1", None],
    ),
    (
        "integer_accepts_whole_float_rejected",
        {"type": "integer", "minimum": 0, "maximum": 10},
        [0, 5, 10],
        [-1, 11, 5.0, True, False, "5"],
    ),
    (
        "number_bounds",
        {"type": "number", "minimum": 0, "maximum": 1.5},
        [0, 0.001, 1, 1.5],
        [-0.5, 1.5001, True, "1.0"],
    ),
    (
        "string_unicode_codepoint_length",
        {"type": "string", "minLength": 2, "maxLength": 3, "pattern": r"^[^\d]+$"},
        ["ab", "😀😁", "a😀c"],
        ["a", "😀", "abcd", "a1", 12],
    ),
    (
        "enum_json_type_semantics",
        {"enum": [1, "1", False]},
        [1, "1", False],
        [True, 0, "false"],
    ),
    (
        "const_exact_semantics",
        {"type": "object", "properties": {"v": {"const": 0}}, "required": ["v"]},
        [{"v": 0}, {"v": 0.0}],
        [{"v": False}, {"v": "0"}, {}],
    ),
    (
        "tuple_prefix_items_with_false_items",
        {
            "type": "array",
            "prefixItems": [{"type": "string"}, {"type": "integer"}],
            "items": False,
        },
        [[], ["a"], ["a", 1]],
        [["a", 1, 2], [1, "a"], ["a", True]],
    ),
    (
        "tuple_prefix_items_with_tail_schema",
        {
            "type": "array",
            "prefixItems": [{"type": "string"}],
            "items": {"type": "integer"},
        },
        [["head"], ["head", 1, 2]],
        [["head", "tail"], [1, 2]],
    ),
    (
        "local_defs_reference",
        {
            "$defs": {
                "pos_int": {"type": "integer", "minimum": 1},
            },
            "type": "object",
            "properties": {"count": {"$ref": "#/$defs/pos_int"}},
            "required": ["count"],
            "additionalProperties": False,
        },
        [{"count": 1}, {"count": 99}],
        [{"count": 0}, {"count": True}, {"count": 1, "extra": 2}, {}],
    ),
]


@pytest.mark.parametrize(
    ("name", "json_schema", "valid_values", "invalid_values"),
    CONFORMANCE_FIXTURES,
    ids=[f[0] for f in CONFORMANCE_FIXTURES],
)
def test_json_schema_conformance_fixtures(
    name: str,
    json_schema: dict[str, Any],
    valid_values: list[Any],
    invalid_values: list[Any],
) -> None:
    schema = import_json_schema(
        json_schema
        if json_schema.get("type") == "object"
        else {"type": "object", "properties": {"value": json_schema}, "required": ["value"]}
    )
    wrap = json_schema.get("type") != "object"
    for value in valid_values:
        payload = {"value": value} if wrap else value
        errors = schema.validate(payload)
        assert not errors, f"{name}: expected valid for {value!r}, got {errors}"
    for value in invalid_values:
        payload = {"value": value} if wrap else value
        errors = schema.validate(payload)
        assert errors, f"{name}: expected invalid for {value!r}"


def test_json_schema_roundtrip_preserves_conformance() -> None:
    original = {
        "type": "object",
        "properties": {
            "id": {"type": "string", "minLength": 1},
            "tags": {"type": "array", "items": {"type": "string"}},
            "pair": {
                "type": "array",
                "prefixItems": [{"type": "string"}, {"type": "integer"}],
                "items": False,
            },
        },
        "required": ["id"],
        "additionalProperties": False,
    }
    schema = import_json_schema(original)
    exported = export_json_schema(schema)
    reimported = import_json_schema(exported)

    valid_sample = {"id": "abc", "tags": ["x", "y"], "pair": ["k", 2]}
    invalid_sample = {"id": "", "tags": [1], "pair": ["k", 2, 3], "extra": True}

    assert not reimported.validate(valid_sample)
    assert reimported.validate(invalid_sample)


def test_property_based_integer_and_string_edge_cases() -> None:
    rng = random.Random(20261217)
    int_schema = import_json_schema(
        {
            "type": "object",
            "properties": {"v": {"type": "integer", "minimum": -100, "maximum": 100}},
            "required": ["v"],
        }
    )
    num_schema = import_json_schema(
        {"type": "object", "properties": {"v": {"type": "number"}}, "required": ["v"]}
    )
    str_schema = import_json_schema(
        {
            "type": "object",
            "properties": {"v": {"type": "string", "minLength": 1, "maxLength": 12}},
            "required": ["v"],
        }
    )

    for _ in range(100):
        candidate_int = rng.randint(-200, 200)
        expected_valid = -100 <= candidate_int <= 100
        assert (not int_schema.validate({"v": candidate_int})) is expected_valid

        # Booleans must never pass integer validation
        assert int_schema.validate({"v": rng.choice([True, False])})

        # Booleans must never pass number validation
        assert num_schema.validate({"v": rng.choice([True, False])})

        length = rng.randint(0, 16)
        candidate_str = "".join(rng.choice("abc😀") for _ in range(length))
        assert (not str_schema.validate({"v": candidate_str})) is (1 <= length <= 12)


def test_unsupported_json_schema_keywords_rejected_explicitly() -> None:
    with pytest.raises(ValueError):
        import_json_schema({"type": "object", "patternProperties": {"^x_": {"type": "string"}}})
    with pytest.raises(ValueError):
        import_json_schema({"$ref": "https://example.com/schema.json"})
