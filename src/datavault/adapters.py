"""Optional adapters for pandas, Polars, and Apache Arrow."""

from __future__ import annotations

import importlib
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from datavault.schema import Schema


def _require_module(name: str, extra: str) -> Any:
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        raise ImportError(
            f"Optional dependency {name!r} is required; install datavault[{extra}]"
        ) from exc


def _materialize_records(
    records: Iterable[Mapping[str, Any]],
    schema: Schema | None = None,
) -> list[dict[str, Any]]:
    rows = [dict(record) for record in records]
    if schema is not None:
        for index, row in enumerate(rows):
            errors = schema.validate(row)
            if errors:
                raise ValueError(f"record {index} failed schema validation: {errors[0].message}")
    return rows


def to_pandas(records: Iterable[Mapping[str, Any]], *, schema: Schema | None = None) -> Any:
    """Convert records to a pandas.DataFrame."""
    pd = _require_module("pandas", "pandas")
    return pd.DataFrame(_materialize_records(records, schema))


def from_pandas(df: Any) -> list[dict[str, Any]]:
    """Convert a pandas.DataFrame to a list of record dicts."""
    _require_module("pandas", "pandas")
    return [dict(row) for row in df.to_dict(orient="records")]


def to_polars(records: Iterable[Mapping[str, Any]], *, schema: Schema | None = None) -> Any:
    """Convert records to a polars.DataFrame."""
    pl = _require_module("polars", "polars")
    return pl.DataFrame(_materialize_records(records, schema))


def from_polars(df: Any) -> list[dict[str, Any]]:
    """Convert a polars.DataFrame to a list of record dicts."""
    _require_module("polars", "polars")
    return [dict(row) for row in df.to_dicts()]


def to_arrow(records: Iterable[Mapping[str, Any]], *, schema: Schema | None = None) -> Any:
    """Convert records to a pyarrow.Table."""
    pa = _require_module("pyarrow", "arrow")
    return pa.Table.from_pylist(_materialize_records(records, schema))


def from_arrow(table: Any) -> list[dict[str, Any]]:
    """Convert a pyarrow.Table to a list of record dicts."""
    _require_module("pyarrow", "arrow")
    return [dict(row) for row in table.to_pylist()]


def to_columns(
    records: Iterable[Mapping[str, Any]],
    *,
    columns: Sequence[str] | None = None,
    schema: Schema | None = None,
) -> dict[str, list[Any]]:
    """Convert row-oriented ``records`` into a columnar dictionary of lists."""
    rows = _materialize_records(records, schema)
    if not rows:
        return {col: [] for col in (columns or ())}
    cols = list(columns) if columns is not None else list(rows[0].keys())
    return {col: [row.get(col) for row in rows] for col in cols}


def from_columns(columns: Mapping[str, Sequence[Any]]) -> list[dict[str, Any]]:
    """Convert a columnar mapping of equal-length sequences into row-oriented dicts."""
    if not columns:
        return []
    lengths = {len(vals) for vals in columns.values()}
    if len(lengths) != 1:
        raise ValueError("all columns must have the same length")
    row_count = next(iter(lengths))
    keys = list(columns.keys())
    return [{k: columns[k][i] for k in keys} for i in range(row_count)]
