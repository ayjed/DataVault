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


def dataset_to_markdown(
    records: Iterable[Mapping[str, Any]],
    *,
    title: str | None = None,
    columns: Sequence[str] | None = None,
) -> str:
    """Render ``records`` with an optional Markdown heading."""
    table = records_to_markdown(records, columns=columns)
    if not title:
        return table
    return f"## {title}\n\n{table}" if table else f"## {title}"


def profile_to_markdown(profile: Any) -> str:
    """Render a ``DatasetProfile`` as a Markdown summary table."""
    rows = [
        {
            "field": name,
            "total": fp.total_count,
            "non_null": fp.non_null_count,
            "nulls": fp.null_count,
            "distinct": fp.distinct_count,
            "min": fp.min_value if fp.min_value is not None else "",
            "max": fp.max_value if fp.max_value is not None else "",
        }
        for name, fp in profile.fields.items()
    ]
    return dataset_to_markdown(
        rows,
        title=f"Dataset Profile ({profile.row_count} rows)",
        columns=("field", "total", "non_null", "nulls", "distinct", "min", "max"),
    )


def contract_to_markdown(result: Any) -> str:
    """Render a ``ContractResult`` or ``BatchContractResult`` as Markdown."""
    status = "PASS" if result.passed else "FAIL"
    lines = [
        f"## Contract `{result.contract_name}` v{result.contract_version}: {status}",
        "",
    ]
    if hasattr(result, "total_rows"):
        lines.append(
            f"- Rows: {result.total_rows} (invalid: {result.invalid_rows}, "
            f"error rate: {result.error_rate:.2%})"
        )
        violations = result.sample_violations
    else:
        lines.append(f"- Rows: {result.row_count}")
        violations = result.violations
    if violations:
        lines.append("")
        lines.extend(f"- {v}" for v in violations)
    return "\n".join(lines)
