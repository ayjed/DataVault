"""Small, deterministic in-memory query primitives for structured records."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from functools import cmp_to_key
from itertools import islice
from typing import Any

from .paths import MISSING, get_path


@dataclass(frozen=True)
class Predicate:
    """A safe path predicate; operators are explicit and never evaluated as code."""

    path: str
    op: str
    value: Any = None

    def matches(self, record: Mapping[str, Any]) -> bool:
        actual = get_path(record, self.path)
        if self.op == "exists":
            return (actual is not MISSING) is bool(self.value)
        if actual is MISSING:
            return self.op == "ne" and self.value is not MISSING
        if actual is None and self.op in {"gt", "gte", "lt", "lte", "prefix"}:
            return False
        if self.op == "eq":
            return type(actual) is type(self.value) and actual == self.value
        if self.op == "ne":
            return type(actual) is not type(self.value) or actual != self.value
        if self.op == "in":
            return actual in self.value
        if self.op == "prefix":
            return (
                isinstance(actual, str)
                and isinstance(self.value, str)
                and actual.startswith(self.value)
            )
        try:
            if self.op == "gt":
                return bool(actual > self.value)
            if self.op == "gte":
                return bool(actual >= self.value)
            if self.op == "lt":
                return bool(actual < self.value)
            if self.op == "lte":
                return bool(actual <= self.value)
        except TypeError as exc:
            raise TypeError(f"cannot compare {self.path!r} using {self.op}") from exc
        raise ValueError(f"unsupported query operator: {self.op}")


@dataclass(frozen=True)
class SortKey:
    """A nested path and direction for stable multi-key ordering."""

    path: str
    descending: bool = False


def filter_records(
    records: Iterable[Mapping[str, Any]], *predicates: Predicate
) -> Iterator[Mapping[str, Any]]:
    """Yield records matching every predicate without materializing the input."""
    for record in records:
        if all(predicate.matches(record) for predicate in predicates):
            yield record


def sort_records(
    records: Iterable[Mapping[str, Any]], *keys: SortKey | str
) -> list[Mapping[str, Any]]:
    """Stable sort by nested paths; missing and null values remain last in either direction."""
    normalized = tuple(SortKey(key) if isinstance(key, str) else key for key in keys)

    def compare(left: Mapping[str, Any], right: Mapping[str, Any]) -> int:
        for key in normalized:
            a, b = get_path(left, key.path), get_path(right, key.path)
            a_null, b_null = a is MISSING or a is None, b is MISSING or b is None
            if a_null or b_null:
                result = (a_null > b_null) - (a_null < b_null)
            else:
                try:
                    result = (a > b) - (a < b)
                except TypeError as exc:
                    raise TypeError(f"values at {key.path!r} are not mutually sortable") from exc
            if result:
                return -result if key.descending and not (a_null or b_null) else result
        return 0

    return sorted(records, key=cmp_to_key(compare))


def project_record(record: Mapping[str, Any], paths: Sequence[str]) -> dict[str, Any]:
    """Return present values keyed by their original JSON Pointer; absent paths are skipped."""
    return {path: value for path in paths if (value := get_path(record, path)) is not MISSING}


def group_records(
    records: Iterable[Mapping[str, Any]], *paths: str
) -> dict[Any, list[Mapping[str, Any]]]:
    """Group records by one or more JSON Pointers, preserving first-seen group order.

    A missing path is a distinct group key from a present ``None`` value.
    Group keys must be hashable; each group's records retain input order.
    """
    if not paths:
        raise ValueError("at least one grouping path is required")
    groups: dict[Any, list[Mapping[str, Any]]] = {}
    for record in records:
        values = tuple(get_path(record, path) for path in paths)
        key: Any = values[0] if len(values) == 1 else values
        try:
            hash(key)
        except TypeError as exc:
            raise TypeError("grouping path values must be hashable") from exc
        groups.setdefault(key, []).append(record)
    return groups


def paginate(records: Iterable[Any], *, offset: int = 0, limit: int | None = None) -> Iterator[Any]:
    """Slice an iterable lazily with non-negative offset and limit values."""
    if offset < 0 or (limit is not None and limit < 0):
        raise ValueError("offset and limit must be non-negative")
    return islice(records, offset, None if limit is None else offset + limit)


def distinct_values(records: Iterable[Mapping[str, Any]], pointer: str) -> tuple[Any, ...]:
    """Return distinct non-missing values at ``pointer`` in first-seen order."""
    seen: list[Any] = []
    seen_set: set[Any] = set()
    for record in records:
        val = get_path(record, pointer)
        if val is MISSING:
            continue
        if val not in seen_set:
            seen_set.add(val)
            seen.append(val)
    return tuple(seen)


def count_records(records: Iterable[Mapping[str, Any]], *predicates: Predicate) -> int:
    """Count records matching all ``predicates`` without materializing the stream."""
    return sum(1 for _ in filter_records(records, *predicates))
