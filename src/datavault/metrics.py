"""Lightweight counters and timing metrics collector."""

from __future__ import annotations

import time
from collections import defaultdict
from collections.abc import Iterator
from contextlib import contextmanager


class MetricsCollector:
    """In-memory collector for pipeline counters and timings."""

    def __init__(self) -> None:
        self._counters: dict[str, int] = defaultdict(int)
        self._timings_ms: dict[str, list[float]] = defaultdict(list)

    def increment(self, name: str, value: int = 1) -> None:
        """Increment counter ``name`` by ``value``."""
        self._counters[name] += value

    def record_timing(self, name: str, duration_ms: float) -> None:
        """Record a duration in milliseconds for ``name``."""
        self._timings_ms[name].append(duration_ms)

    def snapshot(self) -> dict[str, object]:
        """Return a JSON-serializable snapshot of counters and timings."""
        return {
            "counters": dict(self._counters),
            "timings_ms": {k: list(v) for k, v in self._timings_ms.items()},
        }

    @contextmanager
    def time_block(self, name: str) -> Iterator[None]:
        """Context manager that records elapsed wall-clock milliseconds under ``name``."""
        start = time.perf_counter()
        try:
            yield
        finally:
            self.record_timing(name, (time.perf_counter() - start) * 1000.0)

    def timing_summary(self, name: str) -> dict[str, float | int] | None:
        """Return count, min_ms, max_ms, and avg_ms for ``name``, or ``None``."""
        samples = self._timings_ms.get(name)
        if not samples:
            return None
        return {
            "count": len(samples),
            "min_ms": min(samples),
            "max_ms": max(samples),
            "avg_ms": sum(samples) / len(samples),
        }

    def reset(self) -> None:
        """Clear all counters and timing samples."""
        self._counters.clear()
        self._timings_ms.clear()
