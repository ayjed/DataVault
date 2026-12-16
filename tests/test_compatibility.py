from datavault import Field, Schema, ValidatorRegistry, compare_schemas


def test_schema_comparison_finds_breaking_and_safe_changes() -> None:
    previous = Schema(
        {
            "name": Field(str, min_length=1),
            "age": Field(int, minimum=0),
            "role": Field(str, choices=("user", "admin")),
            "nickname": Field(str, nullable=True, required=False),
            "address": Field(dict, schema=Schema({"city": Field(str)})),
        },
        additional_properties=True,
    )
    current = Schema(
        {
            "name": Field(str, min_length=3),
            "age": Field((int, float), minimum=0),
            "role": Field(str, choices=("user",)),
            "nickname": Field(str, required=False),
            "address": Field(
                dict, schema=Schema({"city": Field(str), "country": Field(str, default="NG")})
            ),
            "active": Field(bool, default=True),
        }
    )
    changes = compare_schemas(previous, current)
    assert {(change.path, change.kind, change.breaking) for change in changes} == {
        ("/name", "min_length_tightened", True),
        ("/role", "choices_removed", True),
        ("/nickname", "null_disallowed", True),
        ("/address/country", "field_added", False),
        ("/active", "field_added", False),
        ("", "additional_properties_restricted", True),
    }


def test_schema_comparison_marks_removed_or_required_fields_breaking() -> None:
    old = Schema({"old": Field(str), "next": Field(int, required=False)})
    new = Schema({"next": Field(int), "added": Field(str)})
    changes = compare_schemas(old, new)
    assert {(change.path, change.kind, change.breaking) for change in changes} == {
        ("/old", "field_removed", True),
        ("/next", "field_made_required", True),
        ("/added", "field_added", True),
    }


def test_schema_comparison_handles_numeric_widening_and_tightened_arrays() -> None:
    old = Schema({"items": Field(list, items=Field(int), max_items=10)})
    new = Schema({"items": Field(list, items=Field(float), max_items=5)})
    changes = compare_schemas(old, new)
    assert {(change.path, change.kind, change.breaking) for change in changes} == {
        ("/items", "max_items_tightened", True),
    }
    narrowed = compare_schemas(Schema({"value": Field(float)}), Schema({"value": Field(int)}))
    assert [(change.kind, change.breaking) for change in narrowed] == [("type_narrowed", True)]


def test_schema_comparison_tracks_defaults_choices_and_removed_constraints() -> None:
    old = Schema(
        {
            "state": Field(str, choices=("new",), default="new"),
            "name": Field(str),
            "count": Field(int, maximum=10),
            "pattern": Field(str),
            "nested": Field(dict, schema=Schema({"id": Field(int)})),
        }
    )
    new = Schema(
        {
            "state": Field(str, choices=("new", "done"), default="done"),
            "name": Field(str, pattern=r"^[A-Z]+$"),
            "count": Field(int, maximum=20),
            "pattern": Field(str, pattern=r"^[a-z]+$"),
            "nested": Field(dict),
        }
    )
    changes = compare_schemas(old, new)
    assert {(change.path, change.kind, change.breaking) for change in changes} == {
        ("/state", "default_changed", False),
        ("/state", "choices_added", False),
        ("/name", "pattern_added_or_changed", True),
        ("/pattern", "pattern_added_or_changed", True),
        ("/nested", "nested_schema_removed", False),
    }


def test_schema_comparison_reports_new_constraints_only_for_their_instance_type() -> None:
    old = Schema({"text": Field(int)})
    new = Schema({"text": Field(int, min_length=2)})
    assert compare_schemas(old, new) == ()
    old = Schema({"label": Field(str, min_length=1)})
    new = Schema({"label": Field(str, min_length=2)})
    assert compare_schemas(old, new)[0].kind == "min_length_tightened"


def test_schema_comparison_tracks_const_changes_and_json_enum_types() -> None:
    added = compare_schemas(Schema({"value": Field()}), Schema({"value": Field(const=True)}))
    assert [(change.kind, change.breaking) for change in added] == [("const_added", True)]
    changed = compare_schemas(
        Schema({"value": Field(const=1)}), Schema({"value": Field(const=True)})
    )
    assert [(change.kind, change.breaking) for change in changed] == [("const_changed", True)]
    enum_change = compare_schemas(
        Schema({"value": Field(choices=(True,))}),
        Schema({"value": Field(choices=(1,))}),
    )
    assert [(change.kind, change.breaking) for change in enum_change] == [("choices_removed", True)]


def test_schema_comparison_treats_new_asserted_format_as_breaking() -> None:
    changes = compare_schemas(
        Schema({"created": Field(str)}),
        Schema({"created": Field(str, format="date")}),
    )
    assert [(change.kind, change.breaking) for change in changes] == [
        ("format_added_or_changed", True)
    ]


def test_schema_comparison_reports_custom_validator_changes() -> None:
    registry = ValidatorRegistry()
    validator = registry.register("positive", lambda value: value > 0, "must be positive")
    old = Schema({"count": Field(int)})
    new = Schema({"count": Field(int, validators=(validator,))})
    assert [(change.kind, change.breaking) for change in compare_schemas(old, new)] == [
        ("validator_positive_added_or_changed", True)
    ]
