"""Optional adapters for pandas, Polars, and Apache Arrow."""

from __future__ import annotations

import importlib
from collections.abc import Iterable, Mapping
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
