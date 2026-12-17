"""Zero-dependency SQLite interoperability for DataVault records."""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _validate_ident(name: str) -> str:
    if not _IDENT_RE.match(name):
        raise ValueError(f"invalid SQL identifier: {name!r}")
    return f'"{name}"'


def read_sqlite_table(
    conn: sqlite3.Connection,
    table: str,
    *,
    columns: Sequence[str] | None = None,
) -> list[dict[str, Any]]:
    """Read rows from a SQLite table into a list of dicts."""
    table_sql = _validate_ident(table)
    cols_sql = ", ".join(_validate_ident(c) for c in columns) if columns else "*"
    cursor = conn.execute(f"SELECT {cols_sql} FROM {table_sql}")
    col_names = [desc[0] for desc in cursor.description]
    return [dict(zip(col_names, row, strict=True)) for row in cursor.fetchall()]


def write_sqlite_table(
    conn: sqlite3.Connection,
    table: str,
    records: Iterable[Mapping[str, Any]],
    *,
    columns: Sequence[str],
) -> int:
    """Insert records into an existing SQLite table using parameterized queries."""
    table_sql = _validate_ident(table)
    col_tuple = tuple(columns)
    cols_sql = ", ".join(_validate_ident(c) for c in col_tuple)
    placeholders = ", ".join("?" for _ in col_tuple)
    sql = f"INSERT INTO {table_sql} ({cols_sql}) VALUES ({placeholders})"
    rows = [tuple(rec.get(c) for c in col_tuple) for rec in records]
    if not rows:
        return 0
    conn.executemany(sql, rows)
    conn.commit()
    return len(rows)
