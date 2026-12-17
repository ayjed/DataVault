"""Explicit, opt-in type-safe record coercion."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any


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
