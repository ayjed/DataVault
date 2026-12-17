"""Incremental processing and watermark-based change detection."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from datavault.db import _validate_ident, upsert_sqlite_table


@dataclass(frozen=True)
class IncrementalBatch:
    """Result of filtering a record stream by a high-watermark."""

    records: tuple[dict[str, Any], ...]
    next_watermark: Any


def extract_incremental(
    records: Iterable[Mapping[str, Any]],
    *,
    watermark_field: str,
    last_watermark: Any = None,
) -> IncrementalBatch:
    """Return records strictly newer than ``last_watermark`` and the next high-watermark."""
    selected: list[dict[str, Any]] = []
    max_wm = last_watermark

    for rec in records:
        wm = rec.get(watermark_field)
        if wm is None:
            continue
        if last_watermark is None or wm > last_watermark:
            selected.append(dict(rec))
            if max_wm is None or wm > max_wm:
                max_wm = wm

    return IncrementalBatch(records=tuple(selected), next_watermark=max_wm)


def apply_cdc_to_sqlite(
    conn: sqlite3.Connection,
    table: str,
    events: Iterable[Mapping[str, Any]],
    *,
    key_col: str,
    columns: Sequence[str],
) -> dict[str, int]:
    """Apply CDC events (``op`` in ``upsert``/``delete``) to a SQLite table."""
    table_sql = _validate_ident(table)
    key_sql = _validate_ident(key_col)
    upserted = 0
    deleted = 0
    to_upsert: list[Mapping[str, Any]] = []

    for event in events:
        op = str(event.get("op", "upsert")).lower()
        if op in {"insert", "update", "upsert"}:
            to_upsert.append(event)
        elif op == "delete":
            if to_upsert:
                upserted += upsert_sqlite_table(
                    conn, table, to_upsert, columns=columns, conflict_key=key_col
                )
                to_upsert.clear()
            cur = conn.execute(
                f"DELETE FROM {table_sql} WHERE {key_sql} = ?",
                (event.get(key_col),),
            )
            deleted += cur.rowcount
        else:
            raise ValueError(f"unsupported CDC op: {op!r}")

    if to_upsert:
        upserted += upsert_sqlite_table(
            conn, table, to_upsert, columns=columns, conflict_key=key_col
        )
    conn.commit()
    return {"upserted": upserted, "deleted": deleted}


def compute_cdc_events(
    before: Iterable[Mapping[str, Any]],
    after: Iterable[Mapping[str, Any]],
    *,
    key: str,
) -> list[dict[str, Any]]:
    """Diff ``before`` and ``after`` snapshots into ordered insert/update/delete CDC events."""
    before_map = {rec[key]: dict(rec) for rec in before}
    after_map = {rec[key]: dict(rec) for rec in after}
    events: list[dict[str, Any]] = []

    for k, old_rec in before_map.items():
        if k not in after_map:
            events.append({"op": "delete", key: k})
        elif after_map[k] != old_rec:
            events.append({"op": "update", **after_map[k]})

    for k, new_rec in after_map.items():
        if k not in before_map:
            events.append({"op": "insert", **new_rec})

    return events
