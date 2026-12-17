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


def pearson_correlation(
    records: Iterable[Mapping[str, Any]],
    *,
    field_x: str,
    field_y: str,
) -> float | None:
    """Compute Pearson correlation coefficient between two numeric fields in one pass."""
    n = 0
    mean_x = 0.0
    mean_y = 0.0
    c_xy = 0.0
    m2_x = 0.0
    m2_y = 0.0

    for rec in records:
        vx = rec.get(field_x)
        vy = rec.get(field_y)
        if (
            isinstance(vx, (int, float))
            and not isinstance(vx, bool)
            and isinstance(vy, (int, float))
            and not isinstance(vy, bool)
        ):
            fx = float(vx)
            fy = float(vy)
            n += 1
            dx = fx - mean_x
            dy = fy - mean_y
            mean_x += dx / n
            mean_y += dy / n
            c_xy += dx * (fy - mean_y)
            m2_x += dx * (fx - mean_x)
            m2_y += dy * (fy - mean_y)

    if n < 2 or m2_x == 0.0 or m2_y == 0.0:
        return None
    return float(c_xy / ((m2_x * m2_y) ** 0.5))


def compare_summaries(left: Mapping[str, Any], right: Mapping[str, Any]) -> dict[str, Any]:
    """Compare two ``summarize_dataset`` outputs for row count and field differences."""
    left_fields = set(left.get("fields", {}))
    right_fields = set(right.get("fields", {}))
    return {
        "row_count_delta": int(right.get("row_count", 0)) - int(left.get("row_count", 0)),
        "added_fields": sorted(right_fields - left_fields),
        "removed_fields": sorted(left_fields - right_fields),
        "common_fields": sorted(left_fields & right_fields),
    }


def numeric_fields(records: Iterable[Mapping[str, Any]]) -> tuple[str, ...]:
    """Return sorted field names that contain at least one numeric (non-bool) value."""
    found: set[str] = set()
    for rec in records:
        for key, val in rec.items():
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                found.add(key)
    return tuple(sorted(found))
