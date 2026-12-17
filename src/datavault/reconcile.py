"""Dataset comparison and reconciliation."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class FieldChange:
    """Single field difference for a matched record key."""

    field: str
    left_value: Any
    right_value: Any


@dataclass(frozen=True)
class RecordDiff:
    """Differences for a single record key present in both datasets."""

    key: tuple[Any, ...]
    changes: tuple[FieldChange, ...]


@dataclass(frozen=True)
class ReconciliationReport:
    """Summary of differences between two keyed datasets."""

    only_left: tuple[dict[str, Any], ...]
    only_right: tuple[dict[str, Any], ...]
    changed: tuple[RecordDiff, ...]
    unchanged_count: int

    @property
    def is_identical(self) -> bool:
        """Return True when both datasets match on all keys and values."""
        return not self.only_left and not self.only_right and not self.changed


def reconcile_datasets(
    left: Iterable[Mapping[str, Any]],
    right: Iterable[Mapping[str, Any]],
    *,
    key: str | Sequence[str],
    ignore_fields: Sequence[str] = (),
) -> ReconciliationReport:
    """Compare two datasets by ``key`` and report additions, removals, and field diffs."""
    keys = (key,) if isinstance(key, str) else tuple(key)
    ignored = set(ignore_fields)

    left_map = {tuple(r.get(k) for k in keys): dict(r) for r in left}
    right_map = {tuple(r.get(k) for k in keys): dict(r) for r in right}

    only_left = tuple(left_map[k] for k in left_map if k not in right_map)
    only_right = tuple(right_map[k] for k in right_map if k not in left_map)
    changed: list[RecordDiff] = []
    unchanged_count = 0

    for k, lrec in left_map.items():
        if k not in right_map:
            continue
        rrec = right_map[k]
        all_fields = sorted((set(lrec) | set(rrec)) - ignored)
        diffs = tuple(
            FieldChange(field=f, left_value=lrec.get(f), right_value=rrec.get(f))
            for f in all_fields
            if lrec.get(f) != rrec.get(f)
        )
        if diffs:
            changed.append(RecordDiff(key=k, changes=diffs))
        else:
            unchanged_count += 1

    return ReconciliationReport(
        only_left=only_left,
        only_right=only_right,
        changed=tuple(changed),
        unchanged_count=unchanged_count,
    )


def reconcile_to_markdown(report: ReconciliationReport) -> str:
    """Render a ReconciliationReport as a concise Markdown summary."""
    if report.is_identical:
        return "Datasets are identical."
    lines = [
        "| Metric | Count |",
        "| --- | ---: |",
        f"| Unchanged | {report.unchanged_count} |",
        f"| Only Left | {len(report.only_left)} |",
        f"| Only Right | {len(report.only_right)} |",
        f"| Changed | {len(report.changed)} |",
    ]
    return "\n".join(lines)


def reconcile_to_dict(report: ReconciliationReport) -> dict[str, Any]:
    """Convert a ``ReconciliationReport`` into a JSON-serializable summary dict."""
    return {
        "is_identical": report.is_identical,
        "unchanged_count": report.unchanged_count,
        "only_left_count": len(report.only_left),
        "only_right_count": len(report.only_right),
        "changed_count": len(report.changed),
        "only_left": list(report.only_left),
        "only_right": list(report.only_right),
        "changed": [
            {
                "key": diff.key,
                "changes": [
                    {
                        "field": ch.field,
                        "left": ch.left_value,
                        "right": ch.right_value,
                    }
                    for ch in diff.changes
                ],
            }
            for diff in report.changed
        ],
    }
