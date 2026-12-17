from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any

from .schema import _MISSING, Field, Schema, _json_equal, _pointer


@dataclass(frozen=True, slots=True)
class SchemaChange:
    """A stable, path-addressed change between two schema versions."""

    path: str
    kind: str
    breaking: bool
    message: str


def compare_schemas(previous: Schema, current: Schema) -> tuple[SchemaChange, ...]:
    """Report compatibility changes needed to read records from ``previous``.

    A change is breaking when a value accepted by the previous schema can be
    rejected by the current schema. Defaults may make a newly introduced field
    optional. This is a structural comparison; custom validators are not
    available in ``Schema`` and therefore cannot be compared here.
    """
    changes: list[SchemaChange] = []
    for name, old_field in previous.fields.items():
        path = _pointer((name,))
        new_field = current.fields.get(name)
        if new_field is None:
            changes.append(SchemaChange(path, "field_removed", True, "field is no longer accepted"))
            continue
        _compare_field(old_field, new_field, path, changes)
    for name, new_field in current.fields.items():
        if name not in previous.fields:
            required = new_field.required and new_field.default is _MISSING
            changes.append(
                SchemaChange(
                    _pointer((name,)),
                    "field_added",
                    required,
                    "new field is required" if required else "optional field was added",
                )
            )
    if previous.additional_properties and not current.additional_properties:
        changes.append(
            SchemaChange(
                "",
                "additional_properties_restricted",
                True,
                "additional properties are no longer accepted",
            )
        )
    return tuple(changes)


def _compare_field(previous: Field, current: Field, path: str, changes: list[SchemaChange]) -> None:
    old_types = _types(previous.python_type)
    new_types = _types(current.python_type)
    if not _is_widening(old_types, new_types):
        changes.append(SchemaChange(path, "type_narrowed", True, "accepted value types narrowed"))
    if previous.nullable and not current.nullable:
        changes.append(SchemaChange(path, "null_disallowed", True, "null is no longer accepted"))
    if previous.required and not current.required:
        changes.append(
            SchemaChange(path, "field_made_optional", False, "field is no longer required")
        )
    elif not previous.required and current.required and current.default is _MISSING:
        changes.append(SchemaChange(path, "field_made_required", True, "field is now required"))
    if previous.default is not current.default and previous.default != current.default:
        changes.append(SchemaChange(path, "default_changed", False, "default value changed"))
    if previous.choices is None and current.choices is not None:
        changes.append(
            SchemaChange(path, "choices_added", True, "allowed values are now restricted")
        )
    elif previous.choices is not None and current.choices is not None:
        if any(
            not any(_json_equal(value, item) for item in current.choices)
            for value in previous.choices
        ):
            changes.append(
                SchemaChange(
                    path, "choices_removed", True, "one or more values are no longer allowed"
                )
            )
        elif any(
            not any(_json_equal(value, item) for item in previous.choices)
            for value in current.choices
        ):
            changes.append(
                SchemaChange(path, "choices_added", False, "additional values are accepted")
            )
    if previous.const is _MISSING and current.const is not _MISSING:
        changes.append(
            SchemaChange(path, "const_added", True, "the field is now restricted to one value")
        )
    elif previous.const is not _MISSING and current.const is _MISSING:
        changes.append(
            SchemaChange(path, "const_removed", False, "the single-value restriction was removed")
        )
    elif previous.const is not _MISSING and not _json_equal(previous.const, current.const):
        changes.append(SchemaChange(path, "const_changed", True, "the only accepted value changed"))
    for attr, kind, direction in (
        ("minimum", "minimum_tightened", "lower"),
        ("maximum", "maximum_tightened", "upper"),
        ("min_length", "min_length_tightened", "lower"),
        ("max_length", "max_length_tightened", "upper"),
        ("min_items", "min_items_tightened", "lower"),
        ("max_items", "max_items_tightened", "upper"),
        ("min_properties", "min_properties_tightened", "lower"),
        ("max_properties", "max_properties_tightened", "upper"),
    ):
        old_value = getattr(previous, attr)
        new_value = getattr(current, attr)
        if _constraint_applies(attr, previous, current) and _is_tighter(
            old_value, new_value, direction
        ):
            changes.append(SchemaChange(path, kind, True, f"{attr} became more restrictive"))
    if (
        previous.pattern != current.pattern
        and current.pattern is not None
        and _supports(previous, frozenset({str}))
        and _supports(current, frozenset({str}))
    ):
        changes.append(
            SchemaChange(
                path, "pattern_added_or_changed", True, "a pattern restriction was added or changed"
            )
        )
    if (
        current.assert_format
        and current.format is not None
        and (
            not previous.assert_format
            or previous.format != current.format
            or previous.format is None
        )
        and _supports(previous, frozenset({str}))
        and _supports(current, frozenset({str}))
    ):
        changes.append(
            SchemaChange(path, "format_added_or_changed", True, "a string format is now asserted")
        )
    old_validators = {validator.name: validator for validator in previous.validators}
    new_validators = {validator.name: validator for validator in current.validators}
    for name, validator in new_validators.items():
        if name not in old_validators or old_validators[name] != validator:
            changes.append(
                SchemaChange(
                    path,
                    f"validator_{name}_added_or_changed",
                    True,
                    f"validator {name!r} now restricts accepted values",
                )
            )
    for name in old_validators.keys() - new_validators.keys():
        changes.append(
            SchemaChange(
                path,
                f"validator_{name}_removed",
                False,
                f"validator {name!r} no longer restricts accepted values",
            )
        )
    if previous.schema is None and current.schema is not None:
        changes.append(
            SchemaChange(path, "nested_schema_added", True, "object values are now constrained")
        )
    elif previous.schema is not None and current.schema is not None:
        changes.extend(_prefix_changes(compare_schemas(previous.schema, current.schema), path))
    elif previous.schema is not None and current.schema is None:
        changes.append(
            SchemaChange(path, "nested_schema_removed", False, "object values are less constrained")
        )
    if previous.items is None and current.items is not None:
        changes.append(
            SchemaChange(path, "item_schema_added", True, "array values are now constrained")
        )
    elif previous.items is not None and current.items is not None:
        _compare_field(previous.items, current.items, path + "/items", changes)
    elif previous.items is not None and current.items is None:
        changes.append(
            SchemaChange(path, "item_schema_removed", False, "array values are less constrained")
        )


def _types(value: type[Any] | tuple[type[Any], ...] | None) -> frozenset[type[Any]] | None:
    if value is None:
        return None
    return frozenset(value if isinstance(value, tuple) else (value,))


def _is_widening(
    previous: frozenset[type[Any]] | None, current: frozenset[type[Any]] | None
) -> bool:
    if current is None:
        return True
    if previous is None:
        return False
    return previous.issubset(current) or (previous == frozenset({int}) and float in current)


def _supports(field: Field, applicable: frozenset[type[Any]]) -> bool:
    accepted = _types(field.python_type)
    return accepted is None or bool(accepted.intersection(applicable))


def _constraint_applies(attr: str, previous: Field, current: Field) -> bool:
    applicable = {
        "minimum": frozenset({int, float, Decimal, date, datetime, time}),
        "maximum": frozenset({int, float, Decimal, date, datetime, time}),
        "min_length": frozenset({str, bytes}),
        "max_length": frozenset({str, bytes}),
        "min_items": frozenset({list, tuple}),
        "max_items": frozenset({list, tuple}),
        "min_properties": frozenset({dict}),
        "max_properties": frozenset({dict}),
    }[attr]
    return _supports(previous, applicable) and _supports(current, applicable)


def _is_tighter(old: Any, new: Any, direction: str) -> bool:
    if new is None:
        return False
    if old is None:
        return True
    return bool(new > old if direction == "lower" else new < old)


def _prefix_changes(changes: Sequence[SchemaChange], prefix: str) -> list[SchemaChange]:
    return [
        SchemaChange(prefix + change.path, change.kind, change.breaking, change.message)
        for change in changes
    ]


def format_compatibility_report(changes: tuple[SchemaChange, ...] | list[SchemaChange]) -> str:
    """Format schema comparison changes into a human-readable summary."""
    breaking = [c for c in changes if c.breaking]
    safe = [c for c in changes if not c.breaking]
    lines: list[str] = []
    if breaking:
        lines.append(f"Breaking changes ({len(breaking)}):")
        lines.extend(f"  - [{c.path}] {c.kind}: {c.message}" for c in breaking)
    if safe:
        lines.append(f"Non-breaking changes ({len(safe)}):")
        lines.extend(f"  - [{c.path}] {c.kind}: {c.message}" for c in safe)
    return "\n".join(lines) if lines else "No schema changes."


def breaking_changes(previous: Schema, current: Schema) -> tuple[SchemaChange, ...]:
    """Return only breaking changes between ``previous`` and ``current`` schemas."""
    return tuple(change for change in compare_schemas(previous, current) if change.breaking)


def is_backward_compatible(previous: Schema, current: Schema) -> bool:
    """Return True when ``current`` has no breaking changes relative to ``previous``."""
    return not breaking_changes(previous, current)


def compatibility_to_dict(changes: Sequence[SchemaChange]) -> dict[str, Any]:
    """Convert schema comparison changes into a JSON-serializable report dictionary."""
    breaking = [c for c in changes if c.breaking]
    non_breaking = [c for c in changes if not c.breaking]
    return {
        "backward_compatible": not breaking,
        "total_changes": len(changes),
        "breaking_count": len(breaking),
        "non_breaking_count": len(non_breaking),
        "changes": [
            {
                "path": c.path,
                "kind": c.kind,
                "breaking": c.breaking,
                "message": c.message,
            }
            for c in changes
        ],
    }
