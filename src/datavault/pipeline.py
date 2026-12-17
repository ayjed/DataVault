"""Composable lazy data transformation pipelines over record iterables."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any

from datavault.aggregate import deduplicate_records
from datavault.schema import Schema


class Pipeline:
    """Lazy, composable transformation pipeline for record streams."""

    def __init__(
        self,
        steps: tuple[Callable[[Iterable[Mapping[str, Any]]], Iterator[dict[str, Any]]], ...] = (),
    ) -> None:
        self._steps = steps

    def _append(
        self,
        step: Callable[[Iterable[Mapping[str, Any]]], Iterator[dict[str, Any]]],
    ) -> Pipeline:
        return Pipeline((*self._steps, step))

    def filter(self, predicate: Callable[[Mapping[str, Any]], bool]) -> Pipeline:
        """Keep only records matching ``predicate``."""

        def _step(records: Iterable[Mapping[str, Any]]) -> Iterator[dict[str, Any]]:
            for rec in records:
                if predicate(rec):
                    yield dict(rec)

        return self._append(_step)

    def map(self, transform: Callable[[Mapping[str, Any]], Mapping[str, Any]]) -> Pipeline:
        """Transform each record using ``transform``."""

        def _step(records: Iterable[Mapping[str, Any]]) -> Iterator[dict[str, Any]]:
            for rec in records:
                yield dict(transform(rec))

        return self._append(_step)

    def select(self, fields: Sequence[str]) -> Pipeline:
        """Project only the specified ``fields`` from each record."""
        field_tuple = tuple(fields)

        def _step(records: Iterable[Mapping[str, Any]]) -> Iterator[dict[str, Any]]:
            for rec in records:
                yield {k: rec[k] for k in field_tuple if k in rec}

        return self._append(_step)

    def rename(self, mapping: Mapping[str, str]) -> Pipeline:
        """Rename fields according to ``mapping``."""
        rename_map = dict(mapping)

        def _step(records: Iterable[Mapping[str, Any]]) -> Iterator[dict[str, Any]]:
            for rec in records:
                yield {rename_map.get(k, k): v for k, v in rec.items()}

        return self._append(_step)

    def deduplicate(self, *, keys: Sequence[str], max_keys: int | None = None) -> Pipeline:
        """Deduplicate records by ``keys``."""
        key_tuple = tuple(keys)

        def _step(records: Iterable[Mapping[str, Any]]) -> Iterator[dict[str, Any]]:
            return deduplicate_records(records, keys=key_tuple, max_keys=max_keys)

        return self._append(_step)

    def validate(self, schema: Schema) -> Pipeline:
        """Validate each record against ``schema``, raising ValueError on failure."""

        def _step(records: Iterable[Mapping[str, Any]]) -> Iterator[dict[str, Any]]:
            for idx, rec in enumerate(records):
                errors = schema.validate(rec)
                if errors:
                    raise ValueError(f"record {idx} failed validation: {errors[0].message}")
                yield dict(rec)

        return self._append(_step)

    def take(self, n: int) -> Pipeline:
        """Yield at most the first ``n`` records from the stream."""
        if n < 0:
            raise ValueError("n must be non-negative")

        def _step(records: Iterable[Mapping[str, Any]]) -> Iterator[dict[str, Any]]:
            for idx, rec in enumerate(records):
                if idx >= n:
                    break
                yield dict(rec)

        return self._append(_step)

    def skip(self, n: int) -> Pipeline:
        """Skip the first ``n`` records from the stream."""
        if n < 0:
            raise ValueError("n must be non-negative")

        def _step(records: Iterable[Mapping[str, Any]]) -> Iterator[dict[str, Any]]:
            for idx, rec in enumerate(records):
                if idx >= n:
                    yield dict(rec)

        return self._append(_step)

    def tap(self, observer: Callable[[Mapping[str, Any]], None]) -> Pipeline:
        """Invoke ``observer`` on each record without modifying the stream."""

        def _step(records: Iterable[Mapping[str, Any]]) -> Iterator[dict[str, Any]]:
            for rec in records:
                item = dict(rec)
                observer(item)
                yield item

        return self._append(_step)

    def fill_na(self, defaults: Mapping[str, Any]) -> Pipeline:
        """Fill missing or ``None`` fields using ``defaults``."""
        default_map = dict(defaults)

        def _step(records: Iterable[Mapping[str, Any]]) -> Iterator[dict[str, Any]]:
            for rec in records:
                out = dict(rec)
                for key, val in default_map.items():
                    if out.get(key) is None:
                        out[key] = val
                yield out

        return self._append(_step)

    def sort_by(
        self,
        key: str | Callable[[Mapping[str, Any]], Any],
        *,
        reverse: bool = False,
    ) -> Pipeline:
        """Sort stream records by field name ``key`` or callable key function."""
        key_fn: Callable[[Mapping[str, Any]], Any] = (
            (lambda r: r.get(key)) if isinstance(key, str) else key
        )

        def _step(records: Iterable[Mapping[str, Any]]) -> Iterator[dict[str, Any]]:
            yield from sorted((dict(r) for r in records), key=key_fn, reverse=reverse)

        return self._append(_step)

    def drop(self, fields: Sequence[str]) -> Pipeline:
        """Remove ``fields`` from each record in the stream."""
        drop_set = set(fields)

        def _step(records: Iterable[Mapping[str, Any]]) -> Iterator[dict[str, Any]]:
            for rec in records:
                yield {k: v for k, v in rec.items() if k not in drop_set}

        return self._append(_step)

    def enumerate_rows(self, *, field: str = "row_index", start: int = 0) -> Pipeline:
        """Attach a sequential integer index under ``field`` to each record."""

        def _step(records: Iterable[Mapping[str, Any]]) -> Iterator[dict[str, Any]]:
            for idx, rec in enumerate(records, start=start):
                out = dict(rec)
                out[field] = idx
                yield out

        return self._append(_step)

    def run(self, records: Iterable[Mapping[str, Any]]) -> Iterator[dict[str, Any]]:
        """Execute the pipeline lazily over ``records``."""
        stream: Iterable[Mapping[str, Any]] = records
        for step in self._steps:
            stream = step(stream)
        for rec in stream:
            yield dict(rec)

    def to_list(self, records: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
        """Execute the pipeline and materialize results as a list."""
        return list(self.run(records))

    def to_ndjson(self, records: Iterable[Mapping[str, Any]], path: str | Path) -> int:
        """Stream pipeline output to an NDJSON file and return row count."""
        import json
        from pathlib import Path as _Path

        count = 0
        with _Path(path).open("w", encoding="utf-8", newline="\n") as handle:
            for rec in self.run(records):
                handle.write(json.dumps(rec, separators=(",", ":"), default=str) + "\n")
                count += 1
        return count

    def to_sqlite(
        self,
        records: Iterable[Mapping[str, Any]],
        conn: Any,
        table: str,
        *,
        columns: Sequence[str],
    ) -> int:
        """Stream pipeline output into an existing SQLite table."""
        from datavault.db import write_sqlite_table

        return write_sqlite_table(conn, table, self.run(records), columns=columns)

    def to_csv(
        self,
        records: Iterable[Mapping[str, Any]],
        path: str | Path,
        *,
        columns: Sequence[str],
    ) -> int:
        """Stream pipeline output to a CSV file and return row count."""
        from datavault.interchange import write_csv

        count = 0

        def _counted() -> Iterator[dict[str, Any]]:
            nonlocal count
            for rec in self.run(records):
                count += 1
                yield rec

        write_csv(_counted(), path, columns=columns)
        return count
