from __future__ import annotations

import base64
import binascii
import copy
import math
import re
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation
from re import Pattern
from types import MappingProxyType
from typing import Any
from uuid import UUID

from .validators import Validator

_MISSING = object()
_SIZE_CONSTRAINTS = {
    "min_length",
    "max_length",
    "min_items",
    "max_items",
    "min_properties",
    "max_properties",
}


def _pointer(path: tuple[str | int, ...]) -> str:
    return "".join("/" + str(part).replace("~", "~0").replace("/", "~1") for part in path)


def _json_equal(left: Any, right: Any) -> bool:
    """Compare JSON values while keeping booleans distinct from numbers."""
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is bool and type(right) is bool and left == right
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return left == right
    if type(left) is not type(right):
        return False
    if isinstance(left, list):
        return len(left) == len(right) and all(
            _json_equal(a, b) for a, b in zip(left, right, strict=True)
        )
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(
            _json_equal(left[key], right[key]) for key in left
        )
    return bool(left == right)


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    """One validation problem, addressed by a JSON Pointer."""

    path: str
    code: str
    message: str

    def __str__(self) -> str:
        return f"{self.path or '/'}: {self.message}"


@dataclass(frozen=True, slots=True)
class RowValidationResult:
    """Validation result for a single record in a stream or batch."""

    row_index: int
    source: str | None
    issues: tuple[ValidationIssue, ...]

    @property
    def is_valid(self) -> bool:
        """Return True when the record passed validation with no issues."""
        return not self.issues


class RecordValidationError(ValueError):
    """Raised when a record contains one or more schema violations."""

    def __init__(self, issues: Sequence[ValidationIssue]) -> None:
        self.issues = tuple(issues)
        super().__init__("; ".join(map(str, self.issues)))


class _StopAfterFirstIssue(Exception):
    """Internal control flow used by first-error validation."""


class _IssueCollector(list[ValidationIssue]):
    def __init__(self, *, first_error: bool) -> None:
        super().__init__()
        self.first_error = first_error

    def append(self, issue: ValidationIssue) -> None:
        super().append(issue)
        if self.first_error:
            raise _StopAfterFirstIssue


@dataclass(frozen=True, slots=True)
class Field:
    """A field definition. Use ``Field(int, minimum=0)`` for constraints."""

    python_type: type[Any] | tuple[type[Any], ...] | None = None
    required: bool = True
    nullable: bool = False
    default: Any = dataclass_field(default=_MISSING, repr=False, compare=False)
    choices: tuple[Any, ...] | None = None
    minimum: int | float | Decimal | date | datetime | time | None = None
    maximum: int | float | Decimal | date | datetime | time | None = None
    min_length: int | None = None
    max_length: int | None = None
    min_items: int | None = None
    max_items: int | None = None
    min_properties: int | None = None
    max_properties: int | None = None
    pattern: str | Pattern[str] | None = None
    format: str | None = None
    assert_format: bool = True
    validators: tuple[Validator, ...] = ()
    schema: Schema | None = None
    items: Field | None = None
    prefix_items: tuple[Field, ...] | None = None
    items_allowed: bool = True
    const: Any = dataclass_field(default=_MISSING, repr=False)
    all_of: tuple[Field, ...] | None = None
    any_of: tuple[Field, ...] | None = None
    one_of: tuple[Field, ...] | None = None
    not_schema: Field | None = None

    def __post_init__(self) -> None:
        if self.default is not _MISSING and self.required:
            object.__setattr__(self, "required", False)
        for name in (
            "minimum",
            "maximum",
            "min_length",
            "max_length",
            "min_items",
            "max_items",
            "min_properties",
            "max_properties",
        ):
            value = getattr(self, name)
            if name in _SIZE_CONSTRAINTS and value is not None and value < 0:
                raise ValueError(f"{name} must be non-negative")
        if self.minimum is not None and self.maximum is not None:
            try:
                lower: Any = self.minimum
                upper: Any = self.maximum
                if lower > upper:
                    raise ValueError("minimum cannot exceed maximum")
            except TypeError as exc:
                raise ValueError("minimum and maximum must have compatible types") from exc
        if (
            self.min_length is not None
            and self.max_length is not None
            and self.min_length > self.max_length
        ):
            raise ValueError("min_length cannot exceed max_length")
        for minimum_name, maximum_name in (
            ("min_length", "max_length"),
            ("min_items", "max_items"),
            ("min_properties", "max_properties"),
        ):
            lower = getattr(self, minimum_name)
            upper = getattr(self, maximum_name)
            if lower is not None and upper is not None and lower > upper:
                raise ValueError(f"{minimum_name} cannot exceed {maximum_name}")
        if self.pattern is not None and isinstance(self.pattern, str):
            object.__setattr__(self, "pattern", re.compile(self.pattern))
        if self.format not in (None, "date", "date-time", "time", "decimal", "base64", "uuid"):
            raise ValueError(f"unsupported format: {self.format!r}")
        if any(not isinstance(validator, Validator) for validator in self.validators):
            raise TypeError("validators must contain Validator instances")
        names = [validator.name for validator in self.validators]
        if len(names) != len(set(names)):
            raise ValueError("field validator names must be unique")
        if self.schema is not None and self.python_type not in (None, dict):
            raise ValueError("schema can only be used with an object field")
        if self.items is not None and self.python_type not in (None, list, tuple):
            raise ValueError("items can only be used with an array field")
        if self.prefix_items is not None and self.python_type not in (None, list, tuple):
            raise ValueError("prefix_items can only be used with an array field")


@dataclass(frozen=True, slots=True)
class Schema:
    """Validate mapping records, nested objects, and arrays of typed values."""

    fields: Mapping[str, Field]
    name: str = "Record"
    additional_properties: bool = False
    all_of: tuple[Schema, ...] | None = None
    any_of: tuple[Schema, ...] | None = None
    one_of: tuple[Schema, ...] | None = None
    not_schema: Schema | None = None

    def __post_init__(self) -> None:
        copied = dict(self.fields)
        if any(not isinstance(key, str) or not key for key in copied):
            raise ValueError("field names must be non-empty strings")
        if any(not isinstance(value, Field) for value in copied.values()):
            raise TypeError("schema values must be Field instances")
        object.__setattr__(self, "fields", MappingProxyType(copied))

    def validate(self, record: Any, *, first_error: bool = False) -> tuple[ValidationIssue, ...]:
        """Return validation issues, or stop as soon as the first is found."""
        issues = _IssueCollector(first_error=first_error)
        try:
            self._validate_object(record, (), issues)
        except _StopAfterFirstIssue:
            pass
        return tuple(issues)

    def validate_flag(self, record: Any) -> dict[str, bool]:
        """Return the JSON Schema recommended flag output: ``{"valid": bool}``."""
        return {"valid": not self.validate(record, first_error=True)}

    def iter_validate(
        self,
        records: Iterable[Any],
        *,
        first_error: bool = False,
        source: str | None = None,
    ) -> Iterator[RowValidationResult]:
        """Lazily validate each record in ``records`` with row-index and source metadata."""
        for index, record in enumerate(records):
            yield RowValidationResult(
                row_index=index,
                source=source,
                issues=self.validate(record, first_error=first_error),
            )

    def validate_many(
        self,
        records: Iterable[Any],
        *,
        first_error: bool = False,
        source: str | None = None,
    ) -> tuple[RowValidationResult, ...]:
        """Validate all records in ``records`` and return immutable row results."""
        return tuple(self.iter_validate(records, first_error=first_error, source=source))

    def load(self, record: Any, *, first_error: bool = False) -> dict[str, Any]:
        """Validate and return a new mapping with defaults materialized."""
        issues = self.validate(record, first_error=first_error)
        if issues:
            raise RecordValidationError(issues)
        result = dict(record)
        for key, spec in self.fields.items():
            if key not in result and spec.default is not _MISSING:
                result[key] = _materialize(spec, spec.default)
            elif key in result and spec.schema is not None and result[key] is not None:
                result[key] = _materialize(spec, result[key])
            elif key in result and spec.items is not None and result[key] is not None:
                start = len(spec.prefix_items or ())
                result[key] = [
                    _materialize(spec.prefix_items[index], item)
                    if spec.prefix_items is not None and index < start
                    else _materialize(spec.items, item)
                    for index, item in enumerate(result[key])
                ]
            elif key in result and spec.prefix_items is not None and result[key] is not None:
                result[key] = [
                    _materialize(item_spec, item)
                    for item_spec, item in zip(spec.prefix_items, result[key], strict=False)
                ] + [copy.deepcopy(item) for item in result[key][len(spec.prefix_items) :]]
        return result

    def _validate_object(
        self, value: Any, path: tuple[str | int, ...], issues: list[ValidationIssue]
    ) -> None:
        self._validate_object_composition(value, path, issues)
        if not isinstance(value, Mapping):
            issues.append(ValidationIssue(_pointer(path), "type", "expected an object"))
            return
        for key, spec in self.fields.items():
            current = path + (key,)
            if key not in value:
                if spec.required:
                    issues.append(
                        ValidationIssue(_pointer(current), "required", "field is required")
                    )
                elif spec.default is not _MISSING:
                    self._validate_field(spec, spec.default, current, issues)
                continue
            self._validate_field(spec, value[key], current, issues)
        if not self.additional_properties:
            for key in value:
                if key not in self.fields:
                    issues.append(
                        ValidationIssue(
                            _pointer(path + (str(key),)),
                            "additional_property",
                            "field is not allowed",
                        )
                    )

    def _validate_object_composition(
        self, value: Any, path: tuple[str | int, ...], issues: list[ValidationIssue]
    ) -> None:
        pointer = _pointer(path)
        for schema in self.all_of or ():
            schema._validate_object(value, path, issues)
        for branches, code, message, exact in (
            (self.any_of, "any_of", "value must match at least one schema", False),
            (self.one_of, "one_of", "value must match exactly one schema", True),
        ):
            if branches is None:
                continue
            matches = sum(not schema.validate(value) for schema in branches)
            if matches == 0 or (exact and matches != 1):
                issues.append(ValidationIssue(pointer, code, message))
        if self.not_schema is not None and not self.not_schema.validate(value):
            issues.append(
                ValidationIssue(pointer, "not", "value must not match the excluded schema")
            )

    def _validate_field(
        self, spec: Field, value: Any, path: tuple[str | int, ...], issues: list[ValidationIssue]
    ) -> None:
        self._validate_field_composition(spec, value, path, issues)
        pointer = _pointer(path)
        if value is None:
            if not spec.nullable:
                issues.append(ValidationIssue(pointer, "null", "null is not allowed"))
            return
        expected = spec.python_type
        if expected is not None:
            types = expected if isinstance(expected, tuple) else (expected,)
            valid = isinstance(value, types)
            if int in types and isinstance(value, bool):
                valid = False
            if date in types and isinstance(value, datetime) and datetime not in types:
                valid = False
            if float in types and isinstance(value, int) and not isinstance(value, bool):
                valid = True
            if not valid:
                labels = ", ".join(t.__name__ for t in types)
                issues.append(ValidationIssue(pointer, "type", f"expected {labels}"))
                return
        if spec.schema is not None:
            spec.schema._validate_object(value, path, issues)
        if spec.items is not None or spec.prefix_items is not None or not spec.items_allowed:
            if not isinstance(value, (list, tuple)):
                issues.append(ValidationIssue(pointer, "type", "expected an array"))
            else:
                prefix = spec.prefix_items or ()
                for index, item in enumerate(value):
                    if index < len(prefix):
                        self._validate_field(prefix[index], item, path + (index,), issues)
                    elif spec.items is not None:
                        self._validate_field(spec.items, item, path + (index,), issues)
                    elif not spec.items_allowed:
                        issues.append(
                            ValidationIssue(
                                _pointer(path + (index,)),
                                "items",
                                "additional array item is not allowed",
                            )
                        )
        if spec.choices is not None and not any(
            _json_equal(value, choice) for choice in spec.choices
        ):
            issues.append(
                ValidationIssue(pointer, "choices", f"value must be one of {spec.choices!r}")
            )
        if spec.const is not _MISSING and not _json_equal(value, spec.const):
            issues.append(ValidationIssue(pointer, "const", f"value must equal {spec.const!r}"))
        if spec.minimum is not None or spec.maximum is not None:
            comparable = isinstance(value, (int, float, Decimal, date, time)) and not isinstance(
                value, bool
            )
            if comparable:
                finite = isinstance(value, (float, Decimal))
                is_finite = not finite or (
                    math.isfinite(value) if isinstance(value, float) else value.is_finite()
                )
                if not is_finite:
                    issues.append(ValidationIssue(pointer, "finite", "number must be finite"))
                else:
                    try:
                        if spec.minimum is not None and value < spec.minimum:
                            issues.append(
                                ValidationIssue(
                                    pointer, "minimum", f"value must be at least {spec.minimum}"
                                )
                            )
                        if spec.maximum is not None and value > spec.maximum:
                            issues.append(
                                ValidationIssue(
                                    pointer, "maximum", f"value must be at most {spec.maximum}"
                                )
                            )
                    except TypeError:
                        issues.append(
                            ValidationIssue(
                                pointer, "constraint_type", "range bound has an incompatible type"
                            )
                        )
        size_constraints = (
            ("length", (str, bytes), spec.min_length, spec.max_length),
            ("items", (list, tuple), spec.min_items, spec.max_items),
            ("properties", (Mapping,), spec.min_properties, spec.max_properties),
        )
        for label, accepted_types, minimum, maximum in size_constraints:
            if isinstance(value, accepted_types):
                size = len(value)
                if minimum is not None and size < minimum:
                    issues.append(
                        ValidationIssue(
                            pointer, f"min_{label}", f"{label} count must be at least {minimum}"
                        )
                    )
                if maximum is not None and size > maximum:
                    issues.append(
                        ValidationIssue(
                            pointer, f"max_{label}", f"{label} count must be at most {maximum}"
                        )
                    )
        if spec.pattern is not None and isinstance(value, str):
            pattern = re.compile(spec.pattern) if isinstance(spec.pattern, str) else spec.pattern
            if not pattern.search(value):
                issues.append(
                    ValidationIssue(pointer, "pattern", "value does not match the required pattern")
                )
        if (
            spec.assert_format
            and spec.format is not None
            and isinstance(value, str)
            and not _matches_format(spec.format, value)
        ):
            issues.append(ValidationIssue(pointer, "format", f"value is not a valid {spec.format}"))
        for validator in spec.validators:
            if not validator.check(value):
                issues.append(
                    ValidationIssue(pointer, f"validator_{validator.name}", validator.message)
                )

    def _validate_field_composition(
        self, spec: Field, value: Any, path: tuple[str | int, ...], issues: list[ValidationIssue]
    ) -> None:
        pointer = _pointer(path)
        for branch in spec.all_of or ():
            self._validate_field(branch, value, path, issues)
        for branches, code, message, exact in (
            (spec.any_of, "any_of", "value must match at least one schema", False),
            (spec.one_of, "one_of", "value must match exactly one schema", True),
        ):
            if branches is None:
                continue
            matches = 0
            for branch in branches:
                branch_issues: list[ValidationIssue] = []
                self._validate_field(branch, value, path, branch_issues)
                matches += not branch_issues
            if matches == 0 or (exact and matches != 1):
                issues.append(ValidationIssue(pointer, code, message))
        if spec.not_schema is not None:
            branch_issues = []
            self._validate_field(spec.not_schema, value, path, branch_issues)
            if not branch_issues:
                issues.append(
                    ValidationIssue(pointer, "not", "value must not match the excluded schema")
                )


def _materialize(spec: Field, value: Any) -> Any:
    if spec.schema is not None:
        return spec.schema.load(value)
    if spec.items is not None:
        start = len(spec.prefix_items or ())
        return [
            _materialize(spec.prefix_items[index], item)
            if spec.prefix_items is not None and index < start
            else _materialize(spec.items, item)
            for index, item in enumerate(value)
        ]
    if spec.prefix_items is not None:
        return [
            _materialize(item_spec, item)
            for item_spec, item in zip(spec.prefix_items, value, strict=False)
        ] + [copy.deepcopy(item) for item in value[len(spec.prefix_items) :]]
    return copy.deepcopy(value)


def _matches_format(format_name: str, value: str) -> bool:
    """Assert supported string formats without converting or normalizing values."""
    try:
        if format_name == "date":
            return (
                bool(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value))
                and date.fromisoformat(value).isoformat() == value
            )
        if format_name in ("date-time", "time"):
            if not re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?(?:Z|[+-][0-9]{2}:[0-9]{2})"
                if format_name == "date-time"
                else r"[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?(?:Z|[+-][0-9]{2}:[0-9]{2})",
                value,
            ):
                return False
            parser = datetime.fromisoformat if format_name == "date-time" else time.fromisoformat
            parser(value.replace("Z", "+00:00"))
            return True
        if format_name == "decimal":
            if not re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", value):
                return False
            return Decimal(value).is_finite()
        if format_name == "base64":
            return base64.b64encode(base64.b64decode(value, validate=True)).decode("ascii") == value
        if format_name == "uuid":
            return str(UUID(value)) == value.lower()
    except (ValueError, InvalidOperation, binascii.Error):
        return False
    return False
