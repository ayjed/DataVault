"""Statistical anomaly detection for numeric record fields."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AnomalyRecord:
    """Flagged numeric outlier with its computed z-score."""

    row_index: int
    field: str
    value: float
    zscore: float


def detect_zscore_anomalies(
    records: Iterable[Mapping[str, Any]],
    *,
    field: str,
    threshold: float = 3.0,
) -> tuple[AnomalyRecord, ...]:
    """Detect numeric outliers in ``field`` whose |z-score| >= ``threshold``."""
    if threshold <= 0:
        raise ValueError("threshold must be positive")

    values: list[tuple[int, float]] = []
    for idx, rec in enumerate(records):
        val = rec.get(field)
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            values.append((idx, float(val)))

    if len(values) < 2:
        return ()

    mean = sum(v for _, v in values) / len(values)
    variance = sum((v - mean) ** 2 for _, v in values) / len(values)
    stddev = variance**0.5
    if stddev == 0.0:
        return ()

    anomalies: list[AnomalyRecord] = []
    for idx, val in values:
        z = (val - mean) / stddev
        if abs(z) >= threshold:
            anomalies.append(AnomalyRecord(row_index=idx, field=field, value=val, zscore=z))
    return tuple(anomalies)
