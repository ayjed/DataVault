from __future__ import annotations

import pytest

from datavault.anomaly import filter_anomalies


def test_filter_anomalies() -> None:
    rows = [{"v": 10}, {"v": 11}, {"v": 12}, {"v": 13}, {"v": 14}, {"v": 500}]
    cleaned = filter_anomalies(rows, field="v", method="iqr", threshold=1.5)
    assert [r["v"] for r in cleaned] == [10, 11, 12, 13, 14]

    with pytest.raises(ValueError):
        filter_anomalies(rows, field="v", method="unknown")
