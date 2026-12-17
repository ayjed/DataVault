from __future__ import annotations

from datavault.metrics import MetricsCollector


def test_metrics_time_block_summary_and_reset() -> None:
    metrics = MetricsCollector()
    metrics.increment("rows", 5)
    with metrics.time_block("parse"):
        _ = sum(range(100))

    summary = metrics.timing_summary("parse")
    assert summary is not None
    assert summary["count"] == 1
    assert summary["min_ms"] >= 0.0
    assert metrics.timing_summary("missing") is None

    metrics.reset()
    assert metrics.snapshot() == {"counters": {}, "timings_ms": {}}
