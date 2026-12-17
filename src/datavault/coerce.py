"""Explicit, opt-in type-safe record coercion."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID


def _to_bool(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        low = val.strip().lower()
        if low in ("true", "1", "yes"):
            return True
        if low in ("false", "0", "no"):
            return False
    raise ValueError(f"cannot coerce {val!r} to bool")


COERCERS: dict[type[Any], Callable[[Any], Any]] = {
    int: int,
    float: float,
    str: str,
    bool: _to_bool,
    Decimal: Decimal,
    date: date.fromisoformat,
    datetime: datetime.fromisoformat,
    UUID: UUID,
}


def coerce_record(
    record: Mapping[str, Any],
    *,
    types: Mapping[str, type[Any]],
) -> dict[str, Any]:
    """Coerce specified fields in ``record`` using ``types`` without mutating input."""
    out = dict(record)
    for field_name, target_type in types.items():
        if field_name not in out or out[field_name] is None:
            continue
        coercer = COERCERS.get(target_type)
        if coercer is None:
            raise ValueError(f"unsupported coercion target type: {target_type!r}")
        out[field_name] = coercer(out[field_name])
    return out


def coerce_stream(
    records: Iterable[Mapping[str, Any]],
    *,
    types: Mapping[str, type[Any]],
    on_error: str = "raise",
) -> Iterator[dict[str, Any]]:
    """Lazily coerce ``records`` using ``types``; ``on_error`` may be 'raise' or 'skip'."""
    if on_error not in {"raise", "skip"}:
        raise ValueError("on_error must be 'raise' or 'skip'")
    for rec in records:
        try:
            yield coerce_record(rec, types=types)
        except (TypeError, ValueError):
            if on_error == "raise":
                raise
