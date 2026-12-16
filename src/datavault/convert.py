"""Loss-aware conversion of common Python values to JSON-compatible data."""

from __future__ import annotations

import base64
import math
from collections.abc import Mapping
from dataclasses import fields, is_dataclass
from datetime import date, datetime, time
from decimal import Decimal
from enum import Enum
from typing import Any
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
