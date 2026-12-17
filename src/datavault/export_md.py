"""Markdown table exporter for record iterables."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any


def records_to_markdown(
    records: Iterable[Mapping[str, Any]],
    *,
    columns: Sequence[str] | None = None,
) -> str:
    """Render ``records`` as a GitHub-flavored Markdown table."""
    rows = [dict(r) for r in records]
    if not rows:
        return ""
    cols = list(columns) if columns is not None else list(rows[0].keys())
    header = "| " + " | ".join(cols) + " |"
    sep = "| " + " | ".join("---" for _ in cols) + " |"
    lines = [header, sep]
    for row in rows:
        cells = [str(row.get(c, "")).replace("|", "\\|") for c in cols]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)
