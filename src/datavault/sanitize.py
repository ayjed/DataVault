"""Security helpers for safe CSV/spreadsheet export."""

from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path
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


_UNSAFE_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')


def sanitize_filename(name: str, *, replacement: str = "_") -> str:
    """Sanitize an untrusted filename, rejecting empty or traversal-only names."""
    cleaned = _UNSAFE_FILENAME_CHARS.sub(replacement, name).strip().lstrip(".")
    if not cleaned or cleaned in {".", ".."}:
        raise ValueError(f"invalid filename: {name!r}")
    return cleaned


def safe_join(base_dir: str | Path, *parts: str) -> Path:
    """Join ``parts`` onto ``base_dir`` and ensure the resolved path stays inside ``base_dir``."""
    base = Path(base_dir).resolve()
    target = base.joinpath(*parts).resolve()
    if target != base and base not in target.parents:
        raise ValueError(f"path escapes base directory: {target}")
    return target
