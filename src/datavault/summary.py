"""High-level dataset summary combining schema inference and profiling."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from datavault.infer import infer_schema
from datavault.profiling import profile_records


def summarize_dataset(
    records: Iterable[Mapping[str, Any]],
    *,
    name: str = "Dataset",
) -> dict[str, Any]:
    """Return a compact summary dict with row count, inferred types, and field stats."""
    rows = [dict(r) for r in records]
    schema = infer_schema(rows, name=name)
    profile = profile_records(rows)
    return {
        "name": name,
        "row_count": profile.row_count,
        "fields": {
            fname: {
                "type": field.python_type.__name__
                if isinstance(field.python_type, type)
                else "any",
                "required": field.required,
                "nullable": field.nullable,
                "null_count": profile.fields[fname].null_count if fname in profile.fields else 0,
                "distinct_count": (
                    profile.fields[fname].distinct_count if fname in profile.fields else 0
                ),
            }
            for fname, field in schema.fields.items()
        },
    }
