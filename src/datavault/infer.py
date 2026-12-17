"""Schema inference and type detection from sample records."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from datavault.schema import Field, Schema


def _infer_python_type(values: list[Any]) -> type[Any]:
    non_null = [v for v in values if v is not None]
    if not non_null:
        return str
    types = {type(v) for v in non_null}
    if types == {bool}:
        return bool
    if types <= {int} and bool not in types:
        return int
    if types <= {int, float} and bool not in types:
        return float
    if types == {str}:
        return str
    if types == {list}:
        return list
    if types == {dict}:
        return dict
    return str


def infer_schema(
    records: Iterable[Mapping[str, Any]],
    *,
    name: str = "Inferred",
    sample_size: int = 1000,
) -> Schema:
    """Infer a Schema from up to ``sample_size`` sample records."""
    samples: list[Mapping[str, Any]] = []
    for idx, rec in enumerate(records):
        if idx >= sample_size:
            break
        samples.append(rec)

    if not samples:
        return Schema({}, name=name)

    all_keys: list[str] = []
    seen: set[str] = set()
    for rec in samples:
        for k in rec:
            if k not in seen:
                seen.add(k)
                all_keys.append(k)

    fields: dict[str, Field] = {}
    for key in all_keys:
        present_count = sum(1 for r in samples if key in r)
        values = [r[key] for r in samples if key in r]
        has_null = any(v is None for v in values)
        py_type = _infer_python_type(values)
        fields[key] = Field(
            py_type,
            required=(present_count == len(samples)),
            nullable=has_null,
        )
    return Schema(fields, name=name)
