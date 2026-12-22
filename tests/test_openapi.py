from __future__ import annotations

from copy import deepcopy

import pytest

from datavault import from_openapi_schema


def test_openapi_31_component_schema_resolves_local_components_without_mutation() -> None:
    document = {
        "openapi": "3.1.0",
        "components": {
            "schemas": {
                "Address/Postal": {
                    "type": "object",
                    "properties": {"postalCode": {"type": "string", "minLength": 3}},
                    "required": ["postalCode"],
                    "additionalProperties": False,
                },
                "Contact": {
                    "type": "object",
                    "properties": {
                        "address": {"$ref": "#/components/schemas/Address~1Postal"}
                    },
                    "required": ["address"],
                    "additionalProperties": False,
                },
            }
        },
    }
    original = deepcopy(document)
    schema = from_openapi_schema(document, "Contact")

    assert schema.name == "Contact"
    assert schema.load({"address": {"postalCode": "10001"}}) == {
        "address": {"postalCode": "10001"}
    }
    issue = schema.validate({"address": {"postalCode": "x"}})[0]
    assert (issue.path, issue.code) == ("/address/postalCode", "min_length")
    assert document == original


def test_openapi_31_adapter_rejects_unsupported_versions_and_missing_components() -> None:
    with pytest.raises(ValueError, match="OpenAPI 3.1"):
        from_openapi_schema(
            {"openapi": "3.0.3", "components": {"schemas": {"User": {}}}}, "User"
        )
    with pytest.raises(ValueError, match="not found"):
        from_openapi_schema(
            {"openapi": "3.1.0", "components": {"schemas": {}}}, "User"
        )


def test_openapi_31_adapter_reuses_json_schema_strict_reference_errors() -> None:
    document = {
        "openapi": "3.1.0",
        "components": {
            "schemas": {
                "User": {
                    "type": "object",
                    "properties": {"address": {"$ref": "https://example.test/address"}},
                }
            }
        },
    }
    with pytest.raises(ValueError, match="local JSON Schema references"):
        from_openapi_schema(document, "User")


def test_openapi_31_adapter_rejects_unknown_schema_dialects() -> None:
    document = {
        "openapi": "3.1.1",
        "jsonSchemaDialect": "https://example.test/custom-dialect",
        "components": {"schemas": {"User": {"type": "object"}}},
    }
    with pytest.raises(ValueError, match="unsupported OpenAPI JSON Schema dialect"):
        from_openapi_schema(document, "User")

    document["jsonSchemaDialect"] = "https://json-schema.org/draft/2020-12/schema"
    assert from_openapi_schema(document, "User").validate({}) == ()


def test_openapi_31_adapter_validates_structure_dialects_and_defs_collisions() -> None:
    with pytest.raises(ValueError, match="components must be an object"):
        from_openapi_schema({"openapi": "3.1.0"}, "User")
    with pytest.raises(ValueError, match="components.schemas must be an object"):
        from_openapi_schema({"openapi": "3.1.0", "components": {}}, "User")
    with pytest.raises(ValueError, match="unsupported OpenAPI schema dialect"):
        from_openapi_schema(
            {
                "openapi": "3.1.0",
                "components": {"schemas": {"User": {"$schema": "https://bad.example/s"}}},
            },
            "User",
        )
    with pytest.raises(ValueError, match="keys must be strings"):
        from_openapi_schema(
            {"openapi": "3.1.0", "components": {"schemas": {"User": {1: "bad"}}}},
            "User",
        )
    with pytest.raises(ValueError, match="component \\$defs must be an object"):
        from_openapi_schema(
            {"openapi": "3.1.0", "components": {"schemas": {"User": {"$defs": []}}}},
            "User",
        )
    with pytest.raises(ValueError, match="conflict with root \\$defs"):
        from_openapi_schema(
            {
                "openapi": "3.1.0",
                "components": {
                    "schemas": {
                        "User": {
                            "type": "object",
                            "$defs": {"User": {"type": "string"}},
                        }
                    }
                },
            },
            "User",
        )
