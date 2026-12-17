"""Streaming data profiling and statistical summaries."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class FieldProfile:
    """Statistical summary for a single field across a record stream."""

    name: str
    total_count: int
    null_count: int
    non_null_count: int
    distinct_count: int
    min_value: Any
    max_value: Any
    numeric_mean: float | None
    numeric_stddev: float | None


@dataclass(frozen=True)
class DatasetProfile:
    """Profile summary for an entire dataset."""

    row_count: int
    fields: dict[str, FieldProfile]


class _FieldAccumulator:
    def __init__(self, name: str, max_distinct: int) -> None:
        self.name = name
        self.max_distinct = max_distinct
        self.total_count = 0
        self.null_count = 0
        self.distinct_values: set[Any] = set()
        self.min_value: Any = None
        self.max_value: Any = None
        self.num_count = 0
        self.num_mean = 0.0
        self.num_m2 = 0.0

    def add(self, value: Any) -> None:
        self.total_count += 1
        if value is None:
            self.null_count += 1
            return

        if len(self.distinct_values) < self.max_distinct:
            try:
                self.distinct_values.add(value)
            except TypeError:
                self.distinct_values.add(repr(value))

        if self.min_value is None or _safe_lt(value, self.min_value):
            self.min_value = value
        if self.max_value is None or _safe_lt(self.max_value, value):
            self.max_value = value

        if isinstance(value, (int, float)) and not isinstance(value, bool):
            self.num_count += 1
            delta = value - self.num_mean
            self.num_mean += delta / self.num_count
            delta2 = value - self.num_mean
            self.num_m2 += delta * delta2

    def build(self) -> FieldProfile:
        non_null = self.total_count - self.null_count
        stddev: float | None = None
        mean: float | None = None
        if self.num_count > 0:
            mean = self.num_mean
            variance = self.num_m2 / self.num_count
            stddev = variance**0.5
        return FieldProfile(
            name=self.name,
            total_count=self.total_count,
            null_count=self.null_count,
            non_null_count=non_null,
            distinct_count=len(self.distinct_values),
            min_value=self.min_value,
            max_value=self.max_value,
            numeric_mean=mean,
            numeric_stddev=stddev,
        )


def _safe_lt(a: Any, b: Any) -> bool:
    try:
        return bool(a < b)
    except TypeError:
        return str(a) < str(b)


def profile_records(
    records: Iterable[Mapping[str, Any]],
    *,
    max_distinct: int = 10_000,
) -> DatasetProfile:
    """Compute a streaming statistical profile over a record iterable."""
    accumulators: dict[str, _FieldAccumulator] = {}
    row_count = 0

    for record in records:
        row_count += 1
        for key in record:
            if key not in accumulators:
                acc = _FieldAccumulator(key, max_distinct=max_distinct)
                acc.total_count = row_count - 1
                acc.null_count = row_count - 1
                accumulators[key] = acc
        for key, acc in accumulators.items():
            acc.add(record.get(key))

    return DatasetProfile(
        row_count=row_count,
        fields={k: acc.build() for k, acc in accumulators.items()},
    )
