from __future__ import annotations

from collections.abc import Mapping
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any

from .paths import split_pointer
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
    "prefixItems",
    "enum",
    "const",
    "allOf",
    "anyOf",
    "oneOf",
    "not",
    "minimum",
    "maximum",
    "minLength",
    "maxLength",
    "minItems",
    "maxItems",
    "minProperties",
    "maxProperties",
    "pattern",
    "format",
    "default",
    "title",
    "description",
    "$schema",
    "$comment",
    "$defs",
    "$ref",
}


def from_json_schema(
    document: Mapping[str, Any], *, name: str = "Record", assert_formats: bool = False
) -> Schema:
    """Build a schema from the supported JSON Schema object subset.

    Local acyclic references into the root ``$defs`` object are expanded.
    External references, recursive references, and validation siblings of
    ``$ref`` are rejected rather than being silently ignored. ``format`` is
    preserved as an annotation unless ``assert_formats`` explicitly enables
    the library's supported string assertions.
    """
    definitions = document.get("$defs", {})
    if not isinstance(definitions, Mapping):
        raise ValueError("$defs must be an object")
    return _read_object(document, name, document, frozenset(), assert_formats)


def _resolve_ref(
    document: Mapping[str, Any],
    registry: Mapping[str, Any],
    active: frozenset[str],
) -> tuple[Mapping[str, Any], frozenset[str]]:
    if "$ref" not in document:
        return document, active
    ref = document["$ref"]
    if not isinstance(ref, str) or not ref.startswith("#/"):
        raise ValueError("only local JSON Schema references are supported")
    try:
        parts = split_pointer(ref[1:])
    except ValueError as exc:
        raise ValueError(f"invalid local JSON Schema reference: {ref!r}") from exc
    if len(parts) < 2 or parts[0] != "$defs":
        raise ValueError("$ref must point into the root $defs object")
    siblings = set(document).difference({"$ref", "$comment", "title", "description"})
    if siblings:
        raise ValueError("$ref validation siblings are unsupported: " + ", ".join(sorted(siblings)))
    if ref in active:
        raise ValueError(f"recursive JSON Schema reference is unsupported: {ref}")
    target: Any = registry
    for part in parts:
        if not isinstance(target, Mapping) or part not in target:
            raise ValueError(f"unresolved local JSON Schema reference: {ref}")
        target = target[part]
    if not isinstance(target, Mapping):
        raise ValueError(f"referenced schema must be an object: {ref}")
    return _resolve_ref(target, registry, active | {ref})


def _read_object(
    document: Mapping[str, Any],
    name: str,
    registry: Mapping[str, Any],
    active_refs: frozenset[str],
    assert_formats: bool,
) -> Schema:
    document, active_refs = _resolve_ref(document, registry, active_refs)
    _check_keywords(document)
    if document.get("type", "object") != "object":
        raise ValueError("the root JSON Schema type must be object")
    if "format" in document:
        raise ValueError("format is supported only on string properties")
    if "const" in document or "enum" in document:
        raise ValueError("root const and enum assertions are not supported")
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
    fields = {
        key: _read_field(spec, key in required_set, registry, active_refs, assert_formats)
        for key, spec in properties.items()
    }
    additional = document.get("additionalProperties", False)
    if not isinstance(additional, bool):
        raise ValueError("additionalProperties must be a boolean")
    actual_name = document.get("title", name)
    if not isinstance(actual_name, str):
        raise ValueError("title must be a string")
    composition = _read_composition(document, registry, active_refs, assert_formats, root=True)
    return Schema(
        fields,
        name=actual_name,
        additional_properties=additional,
        **composition,
    )


def _read_field(
    document: Any,
    required: bool,
    registry: Mapping[str, Any],
    active_refs: frozenset[str],
    assert_formats: bool,
) -> Field:
    if not isinstance(document, Mapping):
        raise ValueError("each property schema must be an object")
    document, active_refs = _resolve_ref(document, registry, active_refs)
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
    nested = (
        _read_object(document, "Nested", registry, active_refs, assert_formats)
        if type_name == "object"
        else None
    )
    item_value = document.get("items")
    item_spec = (
        _read_field(item_value, True, registry, active_refs, assert_formats)
        if type_name == "array" and isinstance(item_value, Mapping)
        else None
    )
    if (
        type_name == "array"
        and item_value is not None
        and not isinstance(item_value, (bool, Mapping))
    ):
        raise ValueError("items must be a schema object or boolean")
    prefix_value = document.get("prefixItems", [])
    if not isinstance(prefix_value, list):
        raise ValueError("prefixItems must be an array of schema objects")
    if prefix_value and type_name != "array":
        raise ValueError("prefixItems can only be used with array schemas")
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
        "format": document.get("format"),
        "assert_format": assert_formats,
        "const": document.get("const", _MISSING),
        "schema": nested,
        "items": item_spec,
        "prefix_items": (
            tuple(
                _read_field(item, True, registry, active_refs, assert_formats)
                for item in prefix_value
            )
            if "prefixItems" in document
            else None
        ),
        "items_allowed": item_value is not False,
    }
    if default is not _MISSING:
        kwargs["default"] = default
    enum_choices = document.get("enum")
    if enum_choices is not None:
        if not isinstance(enum_choices, list):
            raise ValueError("enum must be an array")
        kwargs["choices"] = tuple(enum_choices)
    kwargs.update(_read_composition(document, registry, active_refs, assert_formats))
    return Field(python_type, **kwargs)


def _read_composition(
    document: Mapping[str, Any],
    registry: Mapping[str, Any],
    active_refs: frozenset[str],
    assert_formats: bool,
    *,
    root: bool = False,
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for keyword, attribute in (
        ("allOf", "all_of"),
        ("anyOf", "any_of"),
        ("oneOf", "one_of"),
    ):
        if keyword not in document:
            continue
        branches = document[keyword]
        if not isinstance(branches, list) or not all(
            isinstance(branch, Mapping) for branch in branches
        ):
            raise ValueError(f"{keyword} must be an array of schema objects")
        if root:
            result[attribute] = tuple(
                _read_object(branch, keyword, registry, active_refs, assert_formats)
                for branch in branches
            )
        else:
            result[attribute] = tuple(
                _read_field(branch, True, registry, active_refs, assert_formats)
                for branch in branches
            )
    if "not" in document:
        branch = document["not"]
        if not isinstance(branch, Mapping):
            raise ValueError("not must be a schema object")
        result["not_schema"] = (
            _read_object(branch, "not", registry, active_refs, assert_formats)
            if root
            else _read_field(branch, True, registry, active_refs, assert_formats)
        )
    return result


def to_json_schema(schema: Schema, *, title: str | None = None) -> dict[str, Any]:
    """Export a DataVault schema as JSON Schema Draft 2020-12."""
    result: dict[str, Any] = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "properties": {key: _write_field(spec) for key, spec in schema.fields.items()},
        "required": [key for key, spec in schema.fields.items() if spec.required],
        "additionalProperties": schema.additional_properties,
    }
    result.update(_write_composition(schema))
    if title or schema.name != "Record":
        result["title"] = title or schema.name
    return result


def _write_field(spec: Field) -> dict[str, Any]:
    if spec.validators:
        raise ValueError("custom validators cannot be represented in JSON Schema")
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
    if spec.prefix_items is not None:
        result["prefixItems"] = [_write_field(item) for item in spec.prefix_items]
    if not spec.items_allowed:
        result["items"] = False
    if spec.choices is not None:
        result["enum"] = list(spec.choices)
    if spec.const is not _MISSING:
        result["const"] = spec.const
    if spec.format is not None:
        result["format"] = spec.format
    result.update(_write_composition(spec))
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
            if source in {"minimum", "maximum"} and isinstance(
                value, (date, datetime, time, Decimal)
            ):
                raise ValueError(
                    f"typed {type(value).__name__} bounds cannot be exported as JSON Schema"
                )
            result[target] = (
                value.pattern if source == "pattern" and hasattr(value, "pattern") else value
            )
    if spec.default is not _MISSING:
        result["default"] = spec.default
    return result


def _write_composition(spec: Schema | Field) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for keyword, attribute in (
        ("allOf", "all_of"),
        ("anyOf", "any_of"),
        ("oneOf", "one_of"),
    ):
        branches = getattr(spec, attribute)
        if branches is not None:
            result[keyword] = [
                to_json_schema(branch) if isinstance(branch, Schema) else _write_field(branch)
                for branch in branches
            ]
    if spec.not_schema is not None:
        result["not"] = (
            to_json_schema(spec.not_schema)
            if isinstance(spec.not_schema, Schema)
            else _write_field(spec.not_schema)
        )
    return result


def _check_keywords(document: Mapping[str, Any]) -> None:
    unsupported = set(document).difference(SUPPORTED)
    if unsupported:
        raise ValueError(f"unsupported JSON Schema keyword(s): {', '.join(sorted(unsupported))}")


def validate_json_schema(
    schema_doc: Mapping[str, Any],
    instance: Any,
    *,
    first_error: bool = False,
) -> tuple[Any, ...]:
    """Compile ``schema_doc`` and validate ``instance``, returning validation issues."""
    return from_json_schema(schema_doc).validate(instance, first_error=first_error)


def validate_json_schema_flag(schema_doc: Mapping[str, Any], instance: Any) -> dict[str, bool]:
    """Compile ``schema_doc`` and return JSON Schema 2020-12 flag output."""
    return from_json_schema(schema_doc).validate_flag(instance)
