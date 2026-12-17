"""Streaming tumbling and sliding windows over record iterables."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Iterator, Mapping
from typing import Any


def tumbling_window(
    records: Iterable[Mapping[str, Any]],
    size: int,
) -> Iterator[list[dict[str, Any]]]:
    """Yield non-overlapping batches of up to ``size`` records."""
    if size <= 0:
        raise ValueError("size must be positive")
    batch: list[dict[str, Any]] = []
    for rec in records:
        batch.append(dict(rec))
        if len(batch) == size:
            yield batch
            batch = []
    if batch:
        yield batch


def sliding_window(
    records: Iterable[Mapping[str, Any]],
    size: int,
    *,
    step: int = 1,
) -> Iterator[list[dict[str, Any]]]:
    """Yield overlapping windows of ``size`` records advancing by ``step``."""
    if size <= 0 or step <= 0:
        raise ValueError("size and step must be positive")
    buf: deque[dict[str, Any]] = deque(maxlen=size)
    since_emit = 0
    for rec in records:
        buf.append(dict(rec))
        if len(buf) == size:
            if since_emit == 0:
                yield list(buf)
            since_emit = (since_emit + 1) % step
