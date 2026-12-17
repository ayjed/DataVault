"""Chunked NDJSON writer for large record streams."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from datavault.db import _validate_ident, upsert_sqlite_table


def write_ndjson_chunks(
    records: Iterable[Mapping[str, Any]],
    output_dir: Path,
    *,
    chunk_size: int = 1000,
    prefix: str = "part",
) -> list[Path]:
    """Write ``records`` into numbered NDJSON files of up to ``chunk_size`` rows."""
    if chunk_size < 1:
        raise ValueError("chunk_size must be >= 1")
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    batch: list[str] = []
    part_idx = 0

    for rec in records:
        batch.append(json.dumps(dict(rec), separators=(",", ":"), default=str) + "\n")
        if len(batch) >= chunk_size:
            p = out_dir / f"{prefix}-{part_idx:05d}.ndjson"
            p.write_text("".join(batch), encoding="utf-8")
            paths.append(p)
            batch.clear()
            part_idx += 1

    if batch:
        p = out_dir / f"{prefix}-{part_idx:05d}.ndjson"
        p.write_text("".join(batch), encoding="utf-8")
        paths.append(p)

    return paths


def write_sqlite_batches(
    conn: sqlite3.Connection,
    table: str,
    records: Iterable[Mapping[str, Any]],
    *,
    columns: Sequence[str],
    batch_size: int = 500,
) -> int:
    """Insert ``records`` into ``table`` in bounded-memory SQLite batches."""
    if batch_size <= 0:
        raise ValueError("batch_size must be positive")
    table_sql = _validate_ident(table)
    col_tuple = tuple(columns)
    cols_sql = ", ".join(_validate_ident(c) for c in col_tuple)
    placeholders = ", ".join("?" for _ in col_tuple)
    sql = f"INSERT INTO {table_sql} ({cols_sql}) VALUES ({placeholders})"

    total = 0
    buf: list[tuple[Any, ...]] = []
    for rec in records:
        buf.append(tuple(rec.get(c) for c in col_tuple))
        if len(buf) >= batch_size:
            conn.executemany(sql, buf)
            total += len(buf)
            buf.clear()
    if buf:
        conn.executemany(sql, buf)
        total += len(buf)
    conn.commit()
    return total


def upsert_sqlite_batches(
    conn: sqlite3.Connection,
    table: str,
    records: Iterable[Mapping[str, Any]],
    *,
    columns: Sequence[str],
    conflict_key: str,
    batch_size: int = 500,
) -> int:
    """Upsert ``records`` into ``table`` in bounded-memory SQLite batches."""
    if batch_size <= 0:
        raise ValueError("batch_size must be positive")
    total = 0
    buf: list[Mapping[str, Any]] = []
    for rec in records:
        buf.append(rec)
        if len(buf) >= batch_size:
            total += upsert_sqlite_table(
                conn, table, buf, columns=columns, conflict_key=conflict_key
            )
            buf.clear()
    if buf:
        total += upsert_sqlite_table(
            conn, table, buf, columns=columns, conflict_key=conflict_key
        )
    return total
