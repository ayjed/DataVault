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
