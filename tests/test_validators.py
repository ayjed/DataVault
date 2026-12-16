from __future__ import annotations

import pytest

from datavault import Field, Schema, ValidatorRegistry, to_json_schema


def test_named_validators_are_reusable_and_report_stable_codes_and_paths() -> None:
    registry = ValidatorRegistry()
    positive = registry.register("positive", lambda value: value > 0, "must be positive")
    assert registry["positive"] is positive
    assert len(registry) == 1

    schema = Schema(
        {"a/b": Field(dict, schema=Schema({"amount": Field(int, validators=(positive,))}))}
    )
    issues = schema.validate({"a/b": {"amount": -1}})
    assert [(issue.path, issue.code, issue.message) for issue in issues] == [
        ("/a~1b/amount", "validator_positive", "must be positive")
    ]
    assert schema.validate({"a/b": {"amount": 1}}) == ()


def test_validator_registry_rejects_duplicate_and_invalid_names() -> None:
    registry = ValidatorRegistry()
    with pytest.raises(ValueError, match="snake_case"):
        registry.register("Not Valid", lambda value: True, "message")
    with pytest.raises(ValueError, match="must not be empty"):
        registry.register("empty_message", lambda value: True, "")
    registry.register("valid_name", lambda value: True, "message")
    with pytest.raises(ValueError, match="already registered"):
        registry.register("valid_name", lambda value: False, "different")


def test_custom_validators_are_not_silently_dropped_from_json_schema() -> None:
    registry = ValidatorRegistry()
    check = registry.register("accepted", lambda value: value == "yes", "expected yes")
    schema = Schema({"answer": Field(str, validators=(check,))})
    with pytest.raises(ValueError, match="cannot be represented"):
        to_json_schema(schema)


def test_first_error_mode_does_not_run_later_custom_validators() -> None:
    registry = ValidatorRegistry()
    called: list[str] = []

    def fail_first(value: object) -> bool:
        called.append("first")
        return False

    def pass_later(value: object) -> bool:
        called.append("later")
        return True

    failing = registry.register("first", fail_first, "first failed")
    later = registry.register("later", pass_later, "later failed")
    schema = Schema(
        {
            "value": Field(int, validators=(failing,)),
            "other": Field(int, validators=(later,)),
        }
    )
    issues = schema.validate({"value": 1, "other": 2}, first_error=True)
    assert [issue.code for issue in issues] == ["validator_first"]
    assert called == ["first"]
