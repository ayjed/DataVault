"""Loss-aware conversion of common Python values to JSON-compatible data."""

from __future__ import annotations

import base64
import binascii
import math
import types
from collections.abc import Mapping, Sequence
from dataclasses import MISSING, fields, is_dataclass
from datetime import date, datetime, time
from decimal import Decimal
from enum import Enum
from typing import (
    Annotated,
    Any,
    Literal,
    Union,
    get_args,
    get_origin,
    get_type_hints,
    is_typeddict,
)
from uuid import UUID

from .paths import escape_token


class ConversionError(TypeError):
    """An unsupported Python value with its JSON Pointer path."""

    def __init__(self, value: Any, path: str, reason: str) -> None:
        self.path = path
        self.value_type = type(value).__name__
        super().__init__(f"{path or '/'}: cannot convert {self.value_type}: {reason}")


def to_jsonable(value: Any, *, bytes_encoding: str | None = None) -> Any:
    """Convert Python records without coercing arbitrary objects or losing Decimal precision.

    Decimal values become exact decimal strings. Dates/times and UUIDs use their
    canonical textual forms. Bytes require an explicit ``'base64'`` encoding.
    Dataclasses, TypedDict instances, mappings and sequences are traversed
    recursively. Cycles and non-string mapping keys are rejected with a path.
    """
    if bytes_encoding not in {None, "base64"}:
        raise ValueError("bytes_encoding must be None or 'base64'")
    active: set[int] = set()

    def convert(item: Any, path: str) -> Any:
        if item is None or isinstance(item, (str, bool, int)):
            return item
        if isinstance(item, float):
            if not math.isfinite(item):
                raise ConversionError(item, path, "non-finite floats are not interoperable JSON")
            return item
        if isinstance(item, Enum):
            return convert(item.value, path)
        if isinstance(item, Decimal):
            if not item.is_finite():
                raise ConversionError(item, path, "non-finite decimals are not supported")
            return format(item, "f")
        if isinstance(item, (datetime, date, time)):
            return item.isoformat()
        if isinstance(item, UUID):
            return str(item)
        if isinstance(item, bytes):
            if bytes_encoding != "base64":
                raise ConversionError(item, path, "pass bytes_encoding='base64' to encode bytes")
            return base64.b64encode(item).decode("ascii")
        is_record = is_dataclass(item) and not isinstance(item, type)
        if isinstance(item, Mapping) or is_record or isinstance(item, (list, tuple)):
            identity = id(item)
            if identity in active:
                raise ConversionError(item, path, "cyclic references are not supported")
            active.add(identity)
            try:
                if is_record:
                    return {
                        field.name: convert(
                            getattr(item, field.name), path + "/" + escape_token(field.name)
                        )
                        for field in fields(item)
                    }
                if isinstance(item, Mapping):
                    result: dict[str, Any] = {}
                    for key, nested in item.items():
                        if not isinstance(key, str):
                            raise ConversionError(
                                nested, path, f"object key {key!r} is not a string"
                            )
                        result[key] = convert(nested, path + "/" + escape_token(key))
                    return result
                return [convert(nested, path + f"/{index}") for index, nested in enumerate(item)]
            finally:
                active.remove(identity)
        raise ConversionError(item, path, "no registered conversion exists")

    return convert(value, "")


def from_jsonable(value: Any, target_type: Any, *, bytes_encoding: str | None = None) -> Any:
    """Construct a typed Python value from JSON data without loose coercion.

    Supports dataclasses, TypedDicts, typed lists/tuples/mappings, unions,
    enums, UUIDs, ISO date/time values, and finite ``Decimal`` strings.
    Primitive conversions are strict (for example, booleans are not integers).
    Bytes require the explicit ``'base64'`` mode. Unknown record keys and
    incompatible values raise :class:`ConversionError` with their JSON Pointer.
    """
    if bytes_encoding not in {None, "base64"}:
        raise ValueError("bytes_encoding must be None or 'base64'")

    def fail(item: Any, path: str, reason: str) -> ConversionError:
        return ConversionError(item, path, reason)

    def convert(item: Any, expected: Any, path: str) -> Any:
        if expected is Any or expected is object:
            return item
        origin, args = get_origin(expected), get_args(expected)
        if origin is Literal:
            if any(type(item) is type(option) and item == option for option in args):
                return item
            raise fail(item, path, f"value is not one of {args!r}")
        if origin is Annotated:
            return convert(item, args[0], path)
        if origin in (Union, types.UnionType):
            errors: list[ConversionError] = []
            for choice in args:
                try:
                    return convert(item, choice, path)
                except ConversionError as exc:
                    errors.append(exc)
            raise fail(item, path, "value does not match any declared union type") from errors[-1]
        if item is None:
            if expected is type(None):
                return None
            raise fail(item, path, f"null is not valid for {expected}")
        if expected is type(None):
            raise fail(item, path, "expected null")
        if expected is bool:
            if type(item) is bool:
                return item
            raise fail(item, path, "expected a boolean")
        if expected is int:
            if type(item) is int:
                return item
            raise fail(item, path, "expected an integer")
        if expected is float:
            if type(item) in (int, float) and math.isfinite(item):
                return float(item)
            raise fail(item, path, "expected a finite number")
        if expected is str:
            if isinstance(item, str):
                return item
            raise fail(item, path, "expected a string")
        if expected is Decimal:
            if isinstance(item, (str, int)) and type(item) is not bool:
                try:
                    number = Decimal(item)
                except Exception as exc:
                    raise fail(item, path, "invalid decimal value") from exc
                if number.is_finite():
                    return number
            raise fail(item, path, "expected a finite decimal string or integer")
        if expected is datetime:
            if isinstance(item, str):
                try:
                    return datetime.fromisoformat(item)
                except ValueError as exc:
                    raise fail(item, path, "invalid ISO datetime") from exc
            raise fail(item, path, "expected an ISO datetime string")
        if expected is date:
            if isinstance(item, str):
                try:
                    return date.fromisoformat(item)
                except ValueError as exc:
                    raise fail(item, path, "invalid ISO date") from exc
            raise fail(item, path, "expected an ISO date string")
        if expected is time:
            if isinstance(item, str):
                try:
                    return time.fromisoformat(item)
                except ValueError as exc:
                    raise fail(item, path, "invalid ISO time") from exc
            raise fail(item, path, "expected an ISO time string")
        if expected is UUID:
            if isinstance(item, str):
                try:
                    return UUID(item)
                except ValueError as exc:
                    raise fail(item, path, "invalid UUID") from exc
            raise fail(item, path, "expected a UUID string")
        if expected is bytes:
            if isinstance(item, str) and bytes_encoding == "base64":
                try:
                    return base64.b64decode(item, validate=True)
                except (ValueError, binascii.Error) as exc:
                    raise fail(item, path, "invalid base64 bytes") from exc
            raise fail(item, path, "expected bytes with bytes_encoding='base64'")
        if isinstance(expected, type) and issubclass(expected, Enum):
            try:
                return expected(item)
            except ValueError as exc:
                raise fail(item, path, f"unknown {expected.__name__} value") from exc
        if origin in (list, Sequence) or expected is list:
            if not isinstance(item, list):
                raise fail(item, path, "expected an array")
            item_type = args[0] if args else Any
            return [
                convert(value, item_type, f"{path}/{index}") for index, value in enumerate(item)
            ]
        if origin is tuple or expected is tuple:
            if not isinstance(item, list):
                raise fail(item, path, "expected an array for a tuple")
            if len(args) == 2 and args[1] is Ellipsis:
                return tuple(
                    convert(value, args[0], f"{path}/{index}") for index, value in enumerate(item)
                )
            if args and len(item) != len(args):
                raise fail(item, path, "tuple length does not match its type")
            return tuple(
                convert(value, args[index] if args else Any, f"{path}/{index}")
                for index, value in enumerate(item)
            )
        if origin in (dict, Mapping) or expected in (dict, Mapping):
            if not isinstance(item, Mapping):
                raise fail(item, path, "expected an object")
            key_type, value_type = args if len(args) == 2 else (str, Any)
            converted: dict[Any, Any] = {}
            for key, nested in item.items():
                parsed_key = convert(key, key_type, path)
                if parsed_key in converted:
                    raise fail(nested, path, f"mapping key collision at {parsed_key!r}")
                converted[parsed_key] = convert(
                    nested, value_type, f"{path}/{escape_token(str(key))}"
                )
            return converted
        if isinstance(expected, type) and (is_dataclass(expected) or is_typeddict(expected)):
            if not isinstance(item, Mapping):
                raise fail(item, path, "expected an object")
            hints = get_type_hints(expected, include_extras=True)
            known = set(hints)
            extra = set(item).difference(known)
            if extra:
                raise fail(item, path, f"unknown field(s): {sorted(map(str, extra))!r}")
            if is_typeddict(expected):
                required = set(getattr(expected, "__required_keys__", set()))
                for key, hint in hints.items():
                    wrapper = getattr(get_origin(hint), "__name__", "")
                    if wrapper == "NotRequired":
                        required.discard(key)
                    elif wrapper == "Required":
                        required.add(key)
                missing = required.difference(item)
                if missing:
                    raise fail(item, path, f"missing required field(s): {sorted(missing)!r}")
                typed_dict_result: dict[str, Any] = {}
                for key, nested in item.items():
                    hint = hints[key]
                    hint_origin = get_origin(hint)
                    if getattr(hint_origin, "__name__", "") in {"Required", "NotRequired"}:
                        hint = get_args(hint)[0]
                    typed_dict_result[key] = convert(nested, hint, f"{path}/{escape_token(key)}")
                return typed_dict_result
            init_fields = {field.name: field for field in fields(expected) if field.init}
            result: dict[str, Any] = {}
            for key, field in init_fields.items():
                if key not in item:
                    if field.default is MISSING and field.default_factory is MISSING:
                        raise fail(item, path, f"missing required field {key!r}")
                    continue
                result[key] = convert(item[key], hints[key], f"{path}/{escape_token(key)}")
            return expected(**result)
        raise fail(item, path, f"no conversion is registered for target {expected!r}")

    return convert(value, target_type, "")


def convert_record(record: Mapping[str, Any], schema: Any) -> dict[str, Any]:
    """Convert raw JSON-like values in ``record`` to the Python types declared by ``schema``."""
    if not isinstance(record, Mapping):
        raise ConversionError(record, "", "expected a mapping record")
    converted: dict[str, Any] = {}
    for key, value in record.items():
        spec = schema.fields.get(key)
        if spec is None or value is None or spec.python_type is None:
            converted[key] = value
            continue
        target = spec.python_type
        if isinstance(target, tuple):
            converted[key] = value
            continue
        try:
            converted[key] = from_jsonable(value, target)
        except ConversionError as exc:
            field_path = f"/{escape_token(str(key))}{exc.path}"
            raise ConversionError(value, field_path, str(exc)) from exc
    return converted


def is_jsonable(value: Any) -> bool:
    """Return True if ``value`` can be converted by :func:`to_jsonable` without error."""
    try:
        to_jsonable(value)
    except (ConversionError, TypeError, ValueError):
        return False
    return True
