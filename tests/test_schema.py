from __future__ import annotations

from datetime import date, datetime, time, timezone
from decimal import Decimal

import pytest

from datavault import Field, RecordValidationError, Schema


def test_load_nested_defaults_without_mutating_input() -> None:
    Address = Schema({"city": Field(str), "country": Field(str, default="NG")})
    User = Schema({"address": Field(dict, schema=Address), "tags": Field(list, items=Field(str))})
    source = {"address": {"city": "Lagos"}, "tags": ["member"]}
    loaded = User.load(source)
    assert loaded == {"address": {"city": "Lagos", "country": "NG"}, "tags": ["member"]}
    assert source == {"address": {"city": "Lagos"}, "tags": ["member"]}


def test_defaults_are_deep_copied() -> None:
    schema = Schema({"labels": Field(list, default=[])})
    first = schema.load({})
    first["labels"].append("changed")
    assert schema.load({}) == {"labels": []}


def test_aggregates_nested_array_and_escaped_pointer_issues() -> None:
    schema = Schema({"a/b": Field(list, items=Field(int, minimum=1))})
    issues = schema.validate({"a/b": [0, "wrong"]})
    assert [(issue.path, issue.code) for issue in issues] == [
        ("/a~1b/0", "minimum"),
        ("/a~1b/1", "type"),
    ]


def test_required_nullable_unknown_and_type_rules() -> None:
    schema = Schema(
        {"id": Field(int), "memo": Field(str, nullable=True)}, additional_properties=False
    )
    issues = schema.validate({"id": True, "memo": None, "extra": 1})
    assert {(issue.path, issue.code) for issue in issues} == {
        ("/id", "type"),
        ("/extra", "additional_property"),
    }
    assert schema.validate({"id": 4, "memo": None}) == ()


def test_load_raises_with_all_issues() -> None:
    schema = Schema({"name": Field(str, min_length=2), "count": Field(int, minimum=0)})
    with pytest.raises(RecordValidationError) as caught:
        schema.load({"name": "", "count": -1})
    assert [issue.code for issue in caught.value.issues] == ["min_length", "minimum"]


def test_numeric_choices_lengths_and_patterns() -> None:
    schema = Schema(
        {
            "score": Field(float, minimum=0, maximum=10),
            "state": Field(str, choices=("new", "done")),
            "token": Field(str, pattern=r"^[A-Z]+$", min_length=2, max_length=4),
        }
    )
    assert schema.validate({"score": 2, "state": "new", "token": "OK"}) == ()
    codes = {
        issue.code
        for issue in schema.validate({"score": float("nan"), "state": "bad", "token": "1"})
    }
    assert codes == {"finite", "choices", "min_length", "pattern"}


def test_non_object_root_and_additional_properties_mode() -> None:
    schema = Schema({"value": Field(int)}, additional_properties=True)
    assert schema.validate([])[0].code == "type"
    assert schema.validate({"value": 1, "extra": 2}) == ()


def test_invalid_schema_declarations_fail_early() -> None:
    with pytest.raises(ValueError):
        Field(int, minimum=5, maximum=1)
    with pytest.raises(ValueError):
        Field(str, min_length=5, max_length=1)
    with pytest.raises(TypeError):
        Schema({"x": int})  # type: ignore[dict-item]


def test_default_values_are_validated_and_nested_defaults_materialized() -> None:
    nested = Schema({"region": Field(str, default="en")})
    schema = Schema(
        {
            "profile": Field(dict, schema=nested, default={}),
            "tags": Field(list, items=Field(str), default=[]),
        }
    )
    assert schema.load({}) == {"profile": {"region": "en"}, "tags": []}
    invalid = Schema({"count": Field(int, default="many")})
    assert invalid.validate({})[0].code == "type"
    with pytest.raises(RecordValidationError):
        invalid.load({})


def test_schema_field_mapping_is_immutable() -> None:
    definitions = {"value": Field(int)}
    schema = Schema(definitions)
    definitions["extra"] = Field(str)
    assert tuple(schema.fields) == ("value",)
    with pytest.raises(TypeError):
        schema.fields["other"] = Field(str)  # type: ignore[index]


def test_first_error_validation_stops_traversal_and_load_reports_only_first_issue() -> None:
    schema = Schema(
        {
            "first": Field(int, minimum=1),
            "nested": Field(
                dict,
                schema=Schema({"name": Field(str, min_length=2), "age": Field(int)}),
            ),
            "last": Field(bool),
        }
    )
    record = {"first": 0, "nested": {"name": "x"}, "last": "no"}
    all_issues = schema.validate(record)
    first = schema.validate(record, first_error=True)
    assert first == all_issues[:1]
    assert first[0].path == "/first"
    with pytest.raises(RecordValidationError) as error:
        schema.load(record, first_error=True)
    assert error.value.issues == first


def test_json_schema_flag_output_returns_only_overall_validity() -> None:
    schema = Schema({"name": Field(str), "count": Field(int, minimum=0)})
    assert schema.validate_flag({"name": "Ada", "count": 3}) == {"valid": True}
    assert schema.validate_flag({"name": "Ada", "count": -1}) == {"valid": False}


def test_explicit_date_decimal_base64_and_uuid_formats_are_asserted_without_coercion() -> None:
    schema = Schema(
        {
            "date": Field(str, format="date"),
            "amount": Field(str, format="decimal"),
            "payload": Field(str, format="base64"),
            "id": Field(str, format="uuid"),
        }
    )
    valid = {
        "date": "2024-02-29",
        "amount": "-12345678901234567890.0001",
        "payload": "SGVsbG8=",
        "id": "550e8400-e29b-41d4-a716-446655440000",
    }
    assert schema.validate(valid) == ()
    assert schema.load(valid) == valid
    issues = schema.validate(
        {"date": "٢٠٢٤-02-29", "amount": "1e3", "payload": "%%%", "id": "nope"}
    )
    assert {(issue.path, issue.code) for issue in issues} == {
        ("/date", "format"),
        ("/amount", "format"),
        ("/payload", "format"),
        ("/id", "format"),
    }
    with pytest.raises(ValueError, match="unsupported format"):
        Field(str, format="guessed")


def test_typed_decimal_temporal_and_binary_bounds_are_applied_exactly() -> None:
    schema = Schema(
        {
            "amount": Field(Decimal, minimum=Decimal("0.10"), maximum=Decimal("2.00")),
            "day": Field(date, minimum=date(2024, 1, 1)),
            "instant": Field(
                datetime,
                minimum=datetime(2024, 1, 1, tzinfo=timezone.utc),
                maximum=datetime(2025, 1, 1, tzinfo=timezone.utc),
            ),
            "clock": Field(time, minimum=time(9), maximum=time(17)),
            "payload": Field(bytes, min_length=2, max_length=4),
        }
    )
    valid = {
        "amount": Decimal("1.005"),
        "day": date(2024, 2, 29),
        "instant": datetime(2024, 6, 1, tzinfo=timezone.utc),
        "clock": time(12),
        "payload": b"abc",
    }
    assert schema.validate(valid) == ()
    assert {
        (issue.path, issue.code)
        for issue in schema.validate(
            {
                **valid,
                "amount": Decimal("0.09"),
                "day": date(2023, 12, 31),
                "clock": time(18),
                "payload": b"x",
            }
        )
    } == {
        ("/amount", "minimum"),
        ("/day", "minimum"),
        ("/clock", "maximum"),
        ("/payload", "min_length"),
    }
    bad_bounds = Schema({"date": Field(date, minimum=datetime(2024, 1, 1))})
    assert [
        (issue.path, issue.code) for issue in bad_bounds.validate({"date": date(2024, 2, 1)})
    ] == [("/date", "constraint_type")]
