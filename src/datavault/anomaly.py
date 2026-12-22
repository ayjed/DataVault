"""Statistical anomaly detection for numeric record fields."""

from __future__ import annotations

import math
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
    if isinstance(threshold, bool) or not math.isfinite(threshold) or threshold <= 0:
        raise ValueError("threshold must be a finite positive number")

    values: list[tuple[int, float]] = []
    for idx, rec in enumerate(records):
        val = rec.get(field)
        if isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(val):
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


def _quantile(sorted_vals: list[float], q: float) -> float:
    pos = q * (len(sorted_vals) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = pos - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def detect_iqr_anomalies(
    records: Iterable[Mapping[str, Any]],
    *,
    field: str,
    factor: float = 1.5,
) -> tuple[AnomalyRecord, ...]:
    """Detect numeric outliers outside ``[Q1 - factor*IQR, Q3 + factor*IQR]``."""
    if isinstance(factor, bool) or not math.isfinite(factor) or factor <= 0:
        raise ValueError("factor must be a finite positive number")

    values: list[tuple[int, float]] = []
    for idx, rec in enumerate(records):
        val = rec.get(field)
        if isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(val):
            values.append((idx, float(val)))

    if len(values) < 4:
        return ()

    ordered = sorted(v for _, v in values)
    q1 = _quantile(ordered, 0.25)
    q3 = _quantile(ordered, 0.75)
    iqr = q3 - q1
    if iqr == 0.0:
        return ()

    lower = q1 - factor * iqr
    upper = q3 + factor * iqr
    median = _quantile(ordered, 0.50)
    return tuple(
        AnomalyRecord(
            row_index=idx,
            field=field,
            value=val,
            zscore=(val - median) / iqr,
        )
        for idx, val in values
        if val < lower or val > upper
    )


def filter_anomalies(
    records: Iterable[Mapping[str, Any]],
    *,
    field: str,
    method: str = "zscore",
    threshold: float = 3.0,
) -> list[dict[str, Any]]:
    """Return records excluding outliers detected by ``'zscore'`` or ``'iqr'``."""
    rows = [dict(r) for r in records]
    if method == "zscore":
        flagged = detect_zscore_anomalies(rows, field=field, threshold=threshold)
    elif method == "iqr":
        flagged = detect_iqr_anomalies(rows, field=field, factor=threshold)
    else:
        raise ValueError(f"unsupported anomaly method: {method!r}")
    bad_indices = {item.row_index for item in flagged}
    return [row for idx, row in enumerate(rows) if idx not in bad_indices]
