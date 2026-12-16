"""Import OpenAPI 3.1 component schemas through the JSON Schema adapter."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from .jsonschema import from_json_schema
from .schema import Schema

_OPENAPI_31 = re.compile(r"^3\.1\.\d+(?:[-+][0-9A-Za-z.-]+)?$")


def _copy_and_rewrite(value: Any) -> Any:
    if isinstance(value, Mapping):
        copied: dict[str, Any] = {}
        for key, child in value.items():
            if not isinstance(key, str):
                raise ValueError("OpenAPI schema object keys must be strings")
            if key == "$ref" and isinstance(child, str):
                child = child.replace("#/components/schemas/", "#/$defs/")
            copied[key] = _copy_and_rewrite(child)
        return copied
    if isinstance(value, list):
        return [_copy_and_rewrite(item) for item in value]
    return value


def from_openapi_schema(
    document: Mapping[str, Any], schema_name: str, *, name: str | None = None
) -> Schema:
    """Import a named OpenAPI 3.1 schema component as a DataVault ``Schema``.

    Components are exposed as a root ``$defs`` registry, and references under
    ``#/components/schemas`` are translated to local ``$defs`` pointers. The
    JSON Schema importer performs validation and rejects unsupported or remote
    references. The input document is never mutated.
    """
    version = document.get("openapi")
    if not isinstance(version, str) or not _OPENAPI_31.fullmatch(version):
        raise ValueError("only OpenAPI 3.1.x documents are supported")
    components = document.get("components")
    if not isinstance(components, Mapping):
        raise ValueError("OpenAPI components must be an object")
    schemas = components.get("schemas")
    if not isinstance(schemas, Mapping):
        raise ValueError("OpenAPI components.schemas must be an object")
    selected = schemas.get(schema_name)
    if not isinstance(selected, Mapping):
        raise ValueError(f"OpenAPI schema component not found: {schema_name!r}")

    root = _copy_and_rewrite(selected)
    definitions = _copy_and_rewrite(schemas)
    own_definitions = root.get("$defs", {})
    if not isinstance(own_definitions, Mapping):
        raise ValueError("component $defs must be an object")
    collisions = set(definitions).intersection(own_definitions)
    if collisions:
        names = ", ".join(sorted(str(item) for item in collisions))
        raise ValueError(f"OpenAPI component names conflict with root $defs: {names}")
    root["$defs"] = {**definitions, **own_definitions}
    return from_json_schema(root, name=name or schema_name)
