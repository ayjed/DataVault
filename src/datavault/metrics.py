"""Lightweight counters and timing metrics collector."""

from __future__ import annotations

from collections import defaultdict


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
