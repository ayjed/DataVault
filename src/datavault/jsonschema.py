from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .schema import _MISSING, Field, Schema

TYPE_MAP: dict[str, type[Any]] = {
    "string": str,
    "integer": int,
    "number": float,
    "boolean": bool,
    "object": dict,
    "array": list,
}
SUPPORTED = {
    "type",
    "properties",
    "required",
    "additionalProperties",
    "items",
    "enum",
    "minimum",
    "maximum",
    "minLength",
    "maxLength",
    "minItems",
    "maxItems",
    "minProperties",
    "maxProperties",
    "pattern",
    "default",
    "title",
    "description",
    "$schema",
}


def from_json_schema(document: Mapping[str, Any], *, name: str = "Record") -> Schema:
    """Build a schema from the supported JSON Schema object subset."""
    return _read_object(document, name)


def _read_object(document: Mapping[str, Any], name: str) -> Schema:
    _check_keywords(document)
    if document.get("type", "object") != "object":
        raise ValueError("the root JSON Schema type must be object")
    properties = document.get("properties", {})
    required = document.get("required", [])
    if not isinstance(properties, Mapping) or not isinstance(required, list):
        raise ValueError("properties must be an object and required must be an array")
    required_set = set(required)
    if not all(isinstance(key, str) for key in required_set):
        raise ValueError("required entries must be strings")
    unknown = required_set.difference(properties)
    if unknown:
        raise ValueError(f"required properties are not defined: {sorted(unknown)!r}")
    fields = {key: _read_field(spec, key in required_set) for key, spec in properties.items()}
    additional = document.get("additionalProperties", False)
    if not isinstance(additional, bool):
        raise ValueError("additionalProperties must be a boolean")
    actual_name = document.get("title", name)
    if not isinstance(actual_name, str):
        raise ValueError("title must be a string")
    return Schema(fields, name=actual_name, additional_properties=additional)


def _read_field(document: Any, required: bool) -> Field:
    if not isinstance(document, Mapping):
        raise ValueError("each property schema must be an object")
    _check_keywords(document)
    type_name = document.get("type")
    nullable = False
    if isinstance(type_name, list):
        nullable = "null" in type_name
        type_choices = [kind for kind in type_name if kind != "null"]
        if len(type_choices) != 1:
            raise ValueError("type unions must contain exactly one non-null type")
        type_name = type_choices[0]
    if type_name is not None and type_name not in TYPE_MAP:
        raise ValueError(f"unsupported JSON Schema type: {type_name!r}")
    python_type = TYPE_MAP.get(type_name) if isinstance(type_name, str) else None
    nested = _read_object(document, "Nested") if type_name == "object" else None
    item_spec = (
        _read_field(document["items"], True)
        if type_name == "array" and "items" in document
        else None
    )
    default = document.get("default", _MISSING)
    kwargs: dict[str, Any] = {
        "required": required and default is _MISSING,
        "nullable": nullable,
        "minimum": document.get("minimum"),
        "maximum": document.get("maximum"),
        "min_length": document.get("minLength"),
        "max_length": document.get("maxLength"),
        "min_items": document.get("minItems"),
        "max_items": document.get("maxItems"),
        "min_properties": document.get("minProperties"),
        "max_properties": document.get("maxProperties"),
        "pattern": document.get("pattern"),
        "schema": nested,
        "items": item_spec,
    }
    if default is not _MISSING:
        kwargs["default"] = default
    enum_choices = document.get("enum")
    if enum_choices is not None:
        if not isinstance(enum_choices, list):
            raise ValueError("enum must be an array")
        kwargs["choices"] = tuple(enum_choices)
    return Field(python_type, **kwargs)


def to_json_schema(schema: Schema, *, title: str | None = None) -> dict[str, Any]:
    """Export a DataVault schema as JSON Schema Draft 2020-12."""
    result: dict[str, Any] = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "properties": {key: _write_field(spec) for key, spec in schema.fields.items()},
        "required": [key for key, spec in schema.fields.items() if spec.required],
        "additionalProperties": schema.additional_properties,
    }
    if title or schema.name != "Record":
        result["title"] = title or schema.name
    return result


def _write_field(spec: Field) -> dict[str, Any]:
    result: dict[str, Any] = {}
    type_name = next((name for name, kind in TYPE_MAP.items() if spec.python_type is kind), None)
    if type_name is not None:
        result["type"] = [type_name, "null"] if spec.nullable else type_name
    elif spec.nullable:
        raise ValueError("cannot export nullable fields without a declared type")
    if spec.schema is not None:
        nested = to_json_schema(spec.schema)
        result.update(
            {key: value for key, value in nested.items() if key not in ("$schema", "title")}
        )
    if spec.items is not None:
        result["items"] = _write_field(spec.items)
    if spec.choices is not None:
        result["enum"] = list(spec.choices)
    for source, target in (
        ("minimum", "minimum"),
        ("maximum", "maximum"),
        ("min_length", "minLength"),
        ("max_length", "maxLength"),
        ("min_items", "minItems"),
        ("max_items", "maxItems"),
        ("min_properties", "minProperties"),
        ("max_properties", "maxProperties"),
        ("pattern", "pattern"),
    ):
        value = getattr(spec, source)
        if value is not None:
            result[target] = (
                value.pattern if source == "pattern" and hasattr(value, "pattern") else value
            )
    if spec.default is not _MISSING:
        result["default"] = spec.default
    return result


def _check_keywords(document: Mapping[str, Any]) -> None:
    unsupported = set(document).difference(SUPPORTED)
    if unsupported:
        raise ValueError(f"unsupported JSON Schema keyword(s): {', '.join(sorted(unsupported))}")
