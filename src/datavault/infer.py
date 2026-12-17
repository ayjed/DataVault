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


def infer_schema_with_constraints(
    records: Iterable[Mapping[str, Any]],
    *,
    name: str = "Inferred",
    sample_size: int = 1000,
) -> Schema:
    """Infer a Schema with numeric min/max, string length bounds, and nested schemas."""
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
        non_null = [v for v in values if v is not None]
        py_type = _infer_python_type(values)

        minimum: int | float | None = None
        maximum: int | float | None = None
        min_length: int | None = None
        max_length: int | None = None
        nested_schema: Schema | None = None

        if py_type in (int, float) and non_null:
            nums = [v for v in non_null if isinstance(v, (int, float)) and not isinstance(v, bool)]
            if nums:
                minimum = min(nums)
                maximum = max(nums)
        elif py_type is str and non_null:
            strs = [v for v in non_null if isinstance(v, str)]
            if strs:
                min_length = min(len(s) for s in strs)
                max_length = max(len(s) for s in strs)
        elif py_type is dict and non_null:
            nested_rows = [v for v in non_null if isinstance(v, Mapping)]
            if nested_rows:
                nested_schema = infer_schema_with_constraints(
                    nested_rows, name=key, sample_size=sample_size
                )

        fields[key] = Field(
            py_type,
            required=(present_count == len(samples)),
            nullable=has_null,
            minimum=minimum,
            maximum=maximum,
            min_length=min_length,
            max_length=max_length,
            schema=nested_schema,
        )
    return Schema(fields, name=name)
