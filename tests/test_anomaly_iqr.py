from __future__ import annotations

from datavault.anomaly import detect_iqr_anomalies


def test_detect_iqr_anomalies() -> None:
    rows = [{"v": 10}, {"v": 11}, {"v": 12}, {"v": 13}, {"v": 14}, {"v": 100}]
    anomalies = detect_iqr_anomalies(rows, field="v", factor=1.5)
    assert len(anomalies) == 1
    assert anomalies[0].row_index == 5
    assert anomalies[0].value == 100.0

    assert detect_iqr_anomalies([{"v": 1}, {"v": 2}], field="v") == ()
