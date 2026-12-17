"""Tests for statistical anomaly detection."""

from __future__ import annotations

from datavault.anomaly import detect_zscore_anomalies


def test_detect_zscore_anomalies() -> None:
    rows = [{"v": 10}, {"v": 11}, {"v": 10}, {"v": 9}, {"v": 10}, {"v": 100}]
    anomalies = detect_zscore_anomalies(rows, field="v", threshold=2.0)
    assert len(anomalies) == 1
    assert anomalies[0].row_index == 5
    assert anomalies[0].value == 100.0
