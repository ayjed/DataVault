"""Streaming tumbling and sliding windows over record iterables."""

from __future__ import annotations

import math
from collections import deque
from collections.abc import Iterable, Iterator, Mapping, Sequence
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


def window_aggregate(
    windows: Iterable[Sequence[Mapping[str, Any]]],
    *,
    field: str,
    op: str = "mean",
) -> Iterator[float]:
    """Compute a streaming numeric aggregation (sum, mean, min, max, count) per window."""
    if op not in {"sum", "mean", "min", "max", "count"}:
        raise ValueError(f"unsupported window op: {op!r}")
    for window in windows:
        vals = [
            float(v)
            for rec in window
            for v in (rec.get(field),)
            if isinstance(v, (int, float)) and not isinstance(v, bool)
        ]
        if op == "count":
            yield float(len(vals))
        elif not vals:
            yield 0.0
        elif op == "sum":
            yield sum(vals)
        elif op == "mean":
            yield sum(vals) / len(vals)
        elif op == "min":
            yield min(vals)
        else:
            yield max(vals)


def session_window(
    records: Iterable[Mapping[str, Any]],
    *,
    timestamp_field: str,
    gap: float | int,
) -> Iterator[list[dict[str, Any]]]:
    """Group ordered ``records`` into sessions separated by ``gap`` on ``timestamp_field``."""
    if isinstance(gap, bool) or not math.isfinite(gap) or gap < 0:
        raise ValueError("gap must be a finite non-negative number")
    session: list[dict[str, Any]] = []
    prev_ts: Any = None
    for rec in records:
        ts = rec.get(timestamp_field)
        if session and prev_ts is not None and ts is not None and (ts - prev_ts) > gap:
            yield session
            session = []
        session.append(dict(rec))
        if ts is not None:
            prev_ts = ts
    if session:
        yield session
