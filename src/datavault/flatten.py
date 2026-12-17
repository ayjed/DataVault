"""Flatten and unflatten nested record dictionaries."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from typing import Any


def flatten_record(
    record: Mapping[str, Any],
    *,
    sep: str = ".",
    prefix: str = "",
) -> dict[str, Any]:
    """Flatten nested mappings into a single-level dict using ``sep``."""
    out: dict[str, Any] = {}
    for key, val in record.items():
        full_key = f"{prefix}{sep}{key}" if prefix else str(key)
        if isinstance(val, Mapping):
            out.update(flatten_record(val, sep=sep, prefix=full_key))
        else:
            out[full_key] = val
    return out


def unflatten_record(
    record: Mapping[str, Any],
    *,
    sep: str = ".",
) -> dict[str, Any]:
    """Unflatten a dotted-key dict back into nested dictionaries."""
    root: dict[str, Any] = {}
    for key, val in record.items():
        parts = str(key).split(sep)
        curr = root
        for part in parts[:-1]:
            nxt = curr.get(part)
            if not isinstance(nxt, dict):
                nxt = {}
                curr[part] = nxt
            curr = nxt
        curr[parts[-1]] = val
    return root


def flatten_records(
    records: Iterable[Mapping[str, Any]],
    *,
    sep: str = ".",
) -> Iterator[dict[str, Any]]:
    """Lazily flatten each record in ``records``."""
    for rec in records:
        yield flatten_record(rec, sep=sep)


def unflatten_records(
    records: Iterable[Mapping[str, Any]],
    *,
    sep: str = ".",
) -> Iterator[dict[str, Any]]:
    """Lazily unflatten each record in ``records``."""
    for rec in records:
        yield unflatten_record(rec, sep=sep)
