"""Dataset partitioning by key."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any


def partition_by(
    records: Iterable[Mapping[str, Any]],
    *,
    key: str,
) -> dict[Any, list[dict[str, Any]]]:
    """Group ``records`` into a dict keyed by ``record.get(key)``."""
    partitions: dict[Any, list[dict[str, Any]]] = {}
    for rec in records:
        partitions.setdefault(rec.get(key), []).append(dict(rec))
    return partitions
