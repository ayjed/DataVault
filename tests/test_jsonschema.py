import pytest

from datavault import Field, Schema, from_json_schema, to_json_schema


def test_json_schema_round_trip_preserves_supported_contract() -> None:
    source = Schema(
        {
            "name": Field(str, min_length=1),
            "score": Field(float, minimum=0, default=0),
            "nickname": Field(str, nullable=True, required=False),
            "tags": Field(list, items=Field(str, choices=("a", "b")), max_items=4),
            "meta": Field(dict, schema=Schema({"active": Field(bool)})),
        },
        name="Profile",
        additional_properties=True,
    )
    exported = to_json_schema(source)
    restored = from_json_schema(exported)
    assert to_json_schema(restored) == exported
    assert (
        restored.validate(
            {"name": "Ada", "nickname": None, "tags": ["a"], "meta": {"active": True}, "extra": 1}
        )
        == ()
    )


def test_json_schema_import_materializes_defaults() -> None:
    schema = from_json_schema(
        {
            "type": "object",
            "properties": {"enabled": {"type": "boolean", "default": True}},
            "required": [],
        }
    )
    assert schema.load({}) == {"enabled": True}


def test_unsupported_keywords_fail_instead_of_being_dropped() -> None:
    try:
        from_json_schema({"type": "object", "$ref": "#/definitions/thing"})
    except ValueError as error:
        assert "$ref" in str(error)
    else:
        raise AssertionError("unsupported references must be rejected")


def test_invalid_required_and_type_union_are_rejected() -> None:
    documents = (
        {"type": "object", "properties": {}, "required": ["missing"]},
        {"type": "object", "properties": {"x": {"type": ["integer", "string"]}}},
    )
    for document in documents:
        try:
            from_json_schema(document)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid input must be rejected")


def test_invalid_root_and_keyword_shapes_are_rejected() -> None:
    invalid = (
        {"type": "string"},
        {"type": "object", "properties": []},
        {"type": "object", "additionalProperties": {}},
        {"type": "object", "title": 12},
        {"type": "object", "properties": {"x": {"type": "wat"}}},
        {"type": "object", "properties": {"x": {"enum": "one"}}},
    )
    for document in invalid:
        try:
            from_json_schema(document)
        except ValueError:
            continue
        raise AssertionError(f"invalid schema was accepted: {document!r}")


def test_nullable_fields_need_a_type_for_export() -> None:
    from datavault import Field

    schema = Schema({"value": Field(nullable=True)})
    try:
        to_json_schema(schema)
    except ValueError as error:
        assert "declared type" in str(error)
    else:
        raise AssertionError("nullable untyped field cannot be represented")


def test_json_schema_uses_type_specific_size_keywords() -> None:
    source = Schema(
        {
            "name": Field(str, min_length=2, max_length=8),
            "items": Field(list, min_items=1, max_items=3),
            "metadata": Field(dict, schema=Schema({}), min_properties=1, max_properties=4),
        }
    )
    properties = to_json_schema(source)["properties"]
    assert properties["name"]["minLength"] == 2
    assert properties["items"]["minItems"] == 1
    assert properties["items"]["maxItems"] == 3
    assert properties["metadata"]["minProperties"] == 1
    assert "minLength" not in properties["items"]
    assert "maxLength" not in properties["metadata"]
    assert to_json_schema(from_json_schema(to_json_schema(source))) == to_json_schema(source)


def test_json_schema_import_resolves_local_defs_references_and_escaped_tokens() -> None:
    schema = from_json_schema(
        {
            "$defs": {
                "Address": {
                    "type": "object",
                    "properties": {"city": {"type": "string"}},
                    "required": ["city"],
                    "additionalProperties": False,
                },
                "AddressAlias": {"$ref": "#/$defs/Address"},
                "Geo/Point": {"type": "string", "minLength": 3},
            },
            "type": "object",
            "properties": {
                "home": {"$ref": "#/$defs/Address"},
                "work": {"$ref": "#/$defs/AddressAlias"},
                "point": {"$ref": "#/$defs/Geo~1Point"},
            },
            "required": ["home"],
            "additionalProperties": False,
        }
    )
    assert schema.load({"home": {"city": "Lagos"}, "work": {"city": "Abuja"}, "point": "xyz"}) == {
        "home": {"city": "Lagos"},
        "work": {"city": "Abuja"},
        "point": "xyz",
    }
    assert schema.validate({"home": {"city": 1}, "point": "x"})


def test_json_schema_references_fail_explicitly_when_unsupported_or_invalid() -> None:
    documents = (
        {"$ref": None},
        {"$ref": "https://example.test/schema.json"},
        {"$ref": "#/$defs/missing"},
        {
            "$defs": {"A": {"$ref": "#/$defs/B"}, "B": {"$ref": "#/$defs/A"}},
            "properties": {"value": {"$ref": "#/$defs/A"}},
        },
        {
            "$defs": {"Text": {"type": "string"}},
            "properties": {"value": {"$ref": "#/$defs/Text", "minLength": 2}},
        },
        {"$defs": [], "properties": {}},
    )
    for document in documents:
        try:
            from_json_schema(document)
        except ValueError:
            continue
        raise AssertionError(f"unsupported or invalid reference was accepted: {document!r}")


def test_json_schema_const_import_export_and_json_type_equality() -> None:
    schema = from_json_schema(
        {
            "type": "object",
            "properties": {
                "status": {"const": "fixed"},
                "enabled": {"const": True},
                "metadata": {"const": {"active": 1}},
            },
        }
    )
    assert schema.validate({"status": "fixed", "enabled": True, "metadata": {"active": 1}}) == ()
    assert {
        issue.code
        for issue in schema.validate(
            {"status": "fixed", "enabled": 1, "metadata": {"active": True}}
        )
    } == {"const"}
    assert to_json_schema(from_json_schema(to_json_schema(schema))) == to_json_schema(schema)


def test_json_schema_enum_distinguishes_booleans_from_numbers() -> None:
    schema = from_json_schema({"type": "object", "properties": {"value": {"enum": [True]}}})
    assert schema.validate({"value": True}) == ()
    assert schema.validate({"value": 1})[0].code == "choices"
    with pytest.raises(ValueError, match="root const and enum"):
        from_json_schema({"const": {"value": 1}})


def test_json_schema_property_composition_uses_boolean_logic() -> None:
    schema = from_json_schema(
        {
            "type": "object",
            "properties": {
                "score": {
                    "allOf": [
                        {"type": "integer", "minimum": 0},
                        {"maximum": 10},
                    ]
                },
                "value": {
                    "anyOf": [
                        {"type": "integer", "minimum": 0},
                        {"type": "string", "minLength": 3},
                    ]
                },
                "kind": {
                    "oneOf": [
                        {"const": "person"},
                        {"enum": ["company", "agency"]},
                    ]
                },
                "secret": {"not": {"const": "public"}},
            },
        }
    )
    assert (
        schema.validate({"score": 8, "value": "good", "kind": "agency", "secret": "private"}) == ()
    )
    issues = schema.validate({"score": 11, "value": False, "kind": "unknown", "secret": "public"})
    assert {(issue.path, issue.code) for issue in issues} == {
        ("/score", "maximum"),
        ("/value", "any_of"),
        ("/kind", "one_of"),
        ("/secret", "not"),
    }
    assert to_json_schema(from_json_schema(to_json_schema(schema))) == to_json_schema(schema)


def test_json_schema_root_composition_and_empty_branch_semantics() -> None:
    schema = from_json_schema(
        {
            "allOf": [
                {
                    "properties": {"id": {"type": "integer"}},
                    "required": ["id"],
                    "additionalProperties": True,
                },
            ],
            "anyOf": [
                {
                    "properties": {"kind": {"const": "person"}},
                    "required": ["kind"],
                    "additionalProperties": True,
                },
                {
                    "properties": {"kind": {"const": "company"}},
                    "required": ["kind"],
                    "additionalProperties": True,
                },
            ],
            "not": {
                "properties": {"blocked": {"const": True}},
                "required": ["blocked"],
                "additionalProperties": True,
            },
            "additionalProperties": True,
        }
    )
    assert schema.validate({"id": 3, "kind": "person"}) == ()
    assert {(issue.path, issue.code) for issue in schema.validate({"id": 3, "kind": "other"})} == {
        ("", "any_of")
    }
    assert {
        (issue.path, issue.code)
        for issue in schema.validate({"id": 3, "kind": "company", "blocked": True})
    } == {("", "not")}
    assert (
        from_json_schema({"anyOf": [], "additionalProperties": True}).validate({})[0].code
        == "any_of"
    )


def test_json_schema_size_rules_apply_only_to_matching_json_types() -> None:
    schema = from_json_schema(
        {
            "type": "object",
            "properties": {
                "text": {"minLength": 2},
                "rows": {"minItems": 2},
                "attrs": {"minProperties": 1},
            },
        }
    )
    assert schema.validate({"text": ["wrong type"], "rows": "wrong type", "attrs": []}) == ()
    issues = schema.validate({"text": "x", "rows": [], "attrs": {}})
    assert [(issue.path, issue.code) for issue in issues] == [
        ("/text", "min_length"),
        ("/rows", "min_items"),
        ("/attrs", "min_properties"),
    ]


def test_json_schema_2020_tuple_arrays_validate_and_round_trip() -> None:
    schema = from_json_schema(
        {
            "type": "object",
            "properties": {
                "row": {
                    "type": "array",
                    "prefixItems": [{"type": "integer"}, {"type": "string"}],
                    "items": {"type": "boolean"},
                },
                "pair": {
                    "type": "array",
                    "prefixItems": [{"type": "string"}, {"type": "integer"}],
                    "items": False,
                },
            },
        }
    )
    assert schema.validate({"row": [1, "name", True], "pair": ["id", 4]}) == ()
    assert {(issue.path, issue.code) for issue in schema.validate({"row": ["bad", "x", 1]})} == {
        ("/row/0", "type"),
        ("/row/2", "type"),
    }
    assert {(issue.path, issue.code) for issue in schema.validate({"pair": ["id", 4, 5]})} == {
        ("/pair/2", "items")
    }
    exported = to_json_schema(schema)
    assert exported["properties"]["row"]["prefixItems"][1] == {"type": "string"}
    assert exported["properties"]["pair"]["items"] is False
    assert to_json_schema(from_json_schema(exported)) == exported


def test_json_schema_formats_are_annotations_by_default_and_assertable_by_opt_in() -> None:
    document = {
        "type": "object",
        "properties": {
            "birth_date": {"type": "string", "format": "date"},
            "amount": {"type": "string", "format": "decimal"},
            "payload": {"type": "string", "format": "base64"},
        },
    }
    annotated = from_json_schema(document)
    invalid = {"birth_date": "2023-02-29", "amount": "1e3", "payload": "%%%"}
    assert annotated.validate(invalid) == ()
    assert to_json_schema(annotated)["properties"] == document["properties"]

    asserting = from_json_schema(document, assert_formats=True)
    assert {(issue.path, issue.code) for issue in asserting.validate(invalid)} == {
        ("/birth_date", "format"),
        ("/amount", "format"),
        ("/payload", "format"),
    }
    assert (
        asserting.validate({"birth_date": "2024-02-29", "amount": "123.40", "payload": "SGVsbG8="})
        == ()
    )
    assert to_json_schema(from_json_schema(to_json_schema(asserting), assert_formats=True)) == (
        to_json_schema(asserting)
    )
