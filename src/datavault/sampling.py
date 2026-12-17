"""Deterministic reservoir and stratified sampling for record streams."""

from __future__ import annotations

import random
from collections import deque
from collections.abc import Iterable, Iterator, Mapping
from typing import Any


def reservoir_sample(
    records: Iterable[Mapping[str, Any]],
    k: int,
    *,
    seed: int = 0,
) -> list[dict[str, Any]]:
    """Return a uniform random sample of up to ``k`` records using Algorithm R."""
    if k < 0:
        raise ValueError("k must be non-negative")
    if k == 0:
        return []
    rng = random.Random(seed)
    reservoir: list[dict[str, Any]] = []
    for idx, rec in enumerate(records):
        if idx < k:
            reservoir.append(dict(rec))
        else:
            j = rng.randint(0, idx)
            if j < k:
                reservoir[j] = dict(rec)
    return reservoir


def stratified_sample(
    records: Iterable[Mapping[str, Any]],
    *,
    key: str,
    per_group: int,
) -> list[dict[str, Any]]:
    """Return up to ``per_group`` records for each distinct value of ``key``."""
    if per_group < 0:
        raise ValueError("per_group must be non-negative")
    buckets: dict[Any, list[dict[str, Any]]] = {}
    for rec in records:
        g = rec.get(key)
        bucket = buckets.setdefault(g, [])
        if len(bucket) < per_group:
            bucket.append(dict(rec))
    result: list[dict[str, Any]] = []
    for bucket in buckets.values():
        result.extend(bucket)
    return result


def iter_every_nth(
    records: Iterable[Mapping[str, Any]],
    n: int,
    *,
    offset: int = 0,
) -> Iterator[dict[str, Any]]:
    """Lazily yield every ``n``-th record starting at ``offset``."""
    if n <= 0:
        raise ValueError("n must be positive")
    if offset < 0:
        raise ValueError("offset must be non-negative")
    for idx, rec in enumerate(records):
        if idx >= offset and (idx - offset) % n == 0:
            yield dict(rec)


def bernoulli_sample(
    records: Iterable[Mapping[str, Any]],
    probability: float,
    *,
    seed: int = 0,
) -> Iterator[dict[str, Any]]:
    """Lazily yield each record independently with ``probability`` in ``[0, 1]``."""
    if not 0.0 <= probability <= 1.0:
        raise ValueError("probability must be between 0.0 and 1.0")
    rng = random.Random(seed)
    for rec in records:
        if rng.random() < probability:
            yield dict(rec)


def head_and_tail(
    records: Iterable[Mapping[str, Any]],
    *,
    head: int = 5,
    tail: int = 5,
) -> dict[str, list[dict[str, Any]]]:
    """Return bounded-memory ``head`` and ``tail`` slices of a record stream."""
    if head < 0 or tail < 0:
        raise ValueError("head and tail must be non-negative")
    head_rows: list[dict[str, Any]] = []
    tail_buf: deque[dict[str, Any]] = deque(maxlen=tail)
    for rec in records:
        item = dict(rec)
        if len(head_rows) < head:
            head_rows.append(item)
        if tail > 0:
            tail_buf.append(item)
    return {"head": head_rows, "tail": list(tail_buf)}
