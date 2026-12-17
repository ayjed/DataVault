"""Dataset partitioning by key."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable, Iterator, Mapping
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


def chunk_records(
    records: Iterable[Mapping[str, Any]],
    size: int,
) -> Iterator[tuple[dict[str, Any], ...]]:
    """Lazily yield fixed-size immutable chunks from ``records``."""
    if size <= 0:
        raise ValueError("size must be positive")
    buf: list[dict[str, Any]] = []
    for rec in records:
        buf.append(dict(rec))
        if len(buf) == size:
            yield tuple(buf)
            buf.clear()
    if buf:
        yield tuple(buf)


def round_robin_partition(
    records: Iterable[Mapping[str, Any]],
    num_buckets: int,
) -> tuple[list[dict[str, Any]], ...]:
    """Distribute ``records`` evenly across ``num_buckets`` lists."""
    if num_buckets <= 0:
        raise ValueError("num_buckets must be positive")
    buckets: tuple[list[dict[str, Any]], ...] = tuple([] for _ in range(num_buckets))
    for idx, rec in enumerate(records):
        buckets[idx % num_buckets].append(dict(rec))
    return buckets


def hash_partition(
    records: Iterable[Mapping[str, Any]],
    *,
    key: str,
    num_buckets: int,
) -> tuple[list[dict[str, Any]], ...]:
    """Deterministically shard ``records`` into ``num_buckets`` by SHA-256 of ``key``."""
    if num_buckets <= 0:
        raise ValueError("num_buckets must be positive")
    buckets: tuple[list[dict[str, Any]], ...] = tuple([] for _ in range(num_buckets))
    for rec in records:
        raw = str(rec.get(key, "")).encode("utf-8")
        bucket_idx = int.from_bytes(hashlib.sha256(raw).digest()[:8], "big") % num_buckets
        buckets[bucket_idx].append(dict(rec))
    return buckets
