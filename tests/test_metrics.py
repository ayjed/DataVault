"""Tests for MetricsCollector."""

from __future__ import annotations

from datavault.metrics import MetricsCollector


def test_metrics_collector() -> None:
    m = MetricsCollector()
    m.increment("rows_read", 10)
    m.increment("rows_read", 5)
    m.record_timing("validate", 12.5)
    snap = m.snapshot()
    assert snap == {"counters": {"rows_read": 15}, "timings_ms": {"validate": [12.5]}}
