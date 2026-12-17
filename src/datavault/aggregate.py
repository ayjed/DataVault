"""Streaming record deduplication and group-by aggregation."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping, Sequence
from typing import Any


def deduplicate_records(
    records: Iterable[Mapping[str, Any]],
    *,
    keys: Sequence[str],
    max_keys: int | None = None,
) -> Iterator[dict[str, Any]]:
    """Yield records with unique key tuples, preserving first-seen order."""
    if not keys:
        raise ValueError("keys must not be empty")
    seen: set[tuple[Any, ...]] = set()
    for record in records:
        key = tuple(record.get(k) for k in keys)
        if key in seen:
            continue
        if max_keys is not None and len(seen) >= max_keys:
            raise ValueError(f"deduplicate_records exceeded max_keys={max_keys}")
        seen.add(key)
        yield dict(record)


def aggregate_records(
    records: Iterable[Mapping[str, Any]],
    *,
    group_by: Sequence[str],
    aggregations: Mapping[str, tuple[str, str]],
) -> list[dict[str, Any]]:
    """Aggregate records by ``group_by`` keys.

    ``aggregations`` maps output field name -> ``(op, source_field)`` where
    ``op`` is one of ``'count'``, ``'sum'``, ``'min'``, ``'max'``, ``'avg'``.
    """
    valid_ops = {"count", "sum", "min", "max", "avg"}
    for out_name, (op, _) in aggregations.items():
        if op not in valid_ops:
            raise ValueError(f"unsupported aggregation op {op!r} for {out_name!r}")

    groups: dict[tuple[Any, ...], dict[str, Any]] = {}
    counts: dict[tuple[Any, ...], dict[str, int]] = {}

    for record in records:
        gkey = tuple(record.get(k) for k in group_by)
        if gkey not in groups:
            base: dict[str, Any] = {k: v for k, v in zip(group_by, gkey, strict=True)}
            for out_name, (op, _) in aggregations.items():
                base[out_name] = 0 if op in ("count", "sum", "avg") else None
            groups[gkey] = base
            counts[gkey] = {out_name: 0 for out_name in aggregations}

        acc = groups[gkey]
        cnt = counts[gkey]
        for out_name, (op, src) in aggregations.items():
            val = record.get(src)
            if op == "count":
                if val is not None:
                    acc[out_name] += 1
            elif val is not None:
                if op in ("sum", "avg"):
                    acc[out_name] += val
                    cnt[out_name] += 1
                elif op == "min":
                    if acc[out_name] is None or val < acc[out_name]:
                        acc[out_name] = val
                elif op == "max":
                    if acc[out_name] is None or val > acc[out_name]:
                        acc[out_name] = val

    result: list[dict[str, Any]] = []
    for gkey, acc in groups.items():
        for out_name, (op, _) in aggregations.items():
            if op == "avg":
                n = counts[gkey][out_name]
                acc[out_name] = (acc[out_name] / n) if n > 0 else None
        result.append(acc)
    return result


def rollup_counts(
    records: Iterable[Mapping[str, Any]],
    *,
    field: str,
) -> dict[Any, int]:
    """Count occurrences of each value of ``field``, sorted by descending count."""
    counts: dict[Any, int] = {}
    for rec in records:
        val = rec.get(field)
        counts[val] = counts.get(val, 0) + 1
    return dict(sorted(counts.items(), key=lambda item: (-item[1], str(item[0]))))


def pivot_counts(
    records: Iterable[Mapping[str, Any]],
    *,
    row_field: str,
    col_field: str,
) -> dict[Any, dict[Any, int]]:
    """Compute a 2D cross-tabulation of record counts by ``row_field`` and ``col_field``."""
    table: dict[Any, dict[Any, int]] = {}
    for rec in records:
        rkey = rec.get(row_field)
        ckey = rec.get(col_field)
        row = table.setdefault(rkey, {})
        row[ckey] = row.get(ckey, 0) + 1
    return table
