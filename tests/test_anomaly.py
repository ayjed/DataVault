"""Tests for statistical anomaly detection."""

from __future__ import annotations

import pytest

from datavault.anomaly import detect_iqr_anomalies, detect_zscore_anomalies, filter_anomalies


def test_detect_zscore_anomalies() -> None:
    rows = [{"v": 10}, {"v": 11}, {"v": 10}, {"v": 9}, {"v": 10}, {"v": 100}]
    anomalies = detect_zscore_anomalies(rows, field="v", threshold=2.0)
    assert len(anomalies) == 1
    assert anomalies[0].row_index == 5
    assert anomalies[0].value == 100.0

    # Too few finite values or zero variance return empty
    assert detect_zscore_anomalies([{"v": 1}, {"v": "skip"}, {"v": float("nan")}], field="v") == ()
    assert detect_zscore_anomalies([{"v": 5}, {"v": 5}, {"v": 5}], field="v") == ()
    assert detect_zscore_anomalies(
        [{"v": 10}, {"v": 10}, {"v": 10}, {"v": float("inf")}, {"v": 100}],
        field="v",
        threshold=1.5,
    )[0].value == 100.0

    for bad in (0, -1.0, float("nan"), float("inf"), True):
        with pytest.raises(ValueError, match="threshold"):
            detect_zscore_anomalies(rows, field="v", threshold=bad)
        with pytest.raises(ValueError, match="factor"):
            detect_iqr_anomalies(rows, field="v", factor=bad)

    # Zero IQR & non-numeric values skipped & zscore filter path
    flat = [{"v": 5}, {"v": 5}, {"v": 5}, {"v": 5}, {"v": "x"}]
    assert detect_iqr_anomalies(flat, field="v") == ()
    cleaned = filter_anomalies(rows, field="v", method="zscore", threshold=2.0)
    assert len(cleaned) == 5
