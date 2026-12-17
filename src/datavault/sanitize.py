"""Security helpers for safe CSV/spreadsheet export."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def escape_csv_formula(value: Any) -> Any:
    """Prefix leading spreadsheet formula characters with a single quote."""
    if isinstance(value, str) and value.startswith(_FORMULA_PREFIXES):
        return f"'{value}"
    return value


def sanitize_csv_record(record: Mapping[str, Any]) -> dict[str, Any]:
    """Return a copy of ``record`` with string values guarded against CSV injection."""
    return {k: escape_csv_formula(v) for k, v in record.items()}
