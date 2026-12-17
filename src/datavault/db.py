"""Zero-dependency SQLite interoperability for DataVault records."""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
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


def _sqlite_column_type(python_type: Any) -> str:
    if python_type is bool or python_type is int:
        return "INTEGER"
    if python_type is float:
        return "REAL"
    if python_type is bytes:
        return "BLOB"
    return "TEXT"


def create_sqlite_table_from_schema(
    conn: sqlite3.Connection,
    table: str,
    schema: Any,
    *,
    primary_key: str | None = None,
    if_not_exists: bool = True,
) -> None:
    """Create a SQLite table matching ``schema`` fields and optional primary key."""
    table_sql = _validate_ident(table)
    col_defs: list[str] = []
    for name, spec in schema.fields.items():
        col_sql = _validate_ident(name)
        col_type = _sqlite_column_type(spec.python_type)
        pk_clause = " PRIMARY KEY" if primary_key == name else ""
        not_null = " NOT NULL" if (spec.required and not spec.nullable) else ""
        col_defs.append(f"{col_sql} {col_type}{pk_clause}{not_null}")
    exists_sql = "IF NOT EXISTS " if if_not_exists else ""
    conn.execute(f"CREATE TABLE {exists_sql}{table_sql} ({', '.join(col_defs)})")
    conn.commit()


def iter_sqlite_table(
    conn: sqlite3.Connection,
    table: str,
    *,
    columns: Sequence[str] | None = None,
    batch_size: int = 500,
) -> Iterator[dict[str, Any]]:
    """Stream rows from a SQLite table in bounded batches."""
    if batch_size <= 0:
        raise ValueError("batch_size must be positive")
    table_sql = _validate_ident(table)
    cols_sql = ", ".join(_validate_ident(c) for c in columns) if columns else "*"
    cursor = conn.execute(f"SELECT {cols_sql} FROM {table_sql}")
    col_names = [desc[0] for desc in cursor.description]
    while True:
        batch = cursor.fetchmany(batch_size)
        if not batch:
            break
        for row in batch:
            yield dict(zip(col_names, row, strict=True))


def upsert_sqlite_table(
    conn: sqlite3.Connection,
    table: str,
    records: Iterable[Mapping[str, Any]],
    *,
    columns: Sequence[str],
    conflict_key: str,
) -> int:
    """Upsert records into a SQLite table using ``ON CONFLICT(conflict_key) DO UPDATE``."""
    table_sql = _validate_ident(table)
    key_sql = _validate_ident(conflict_key)
    col_tuple = tuple(columns)
    if conflict_key not in col_tuple:
        raise ValueError("conflict_key must be included in columns")
    cols_sql = ", ".join(_validate_ident(c) for c in col_tuple)
    placeholders = ", ".join("?" for _ in col_tuple)
    updates = ", ".join(
        f"{_validate_ident(c)} = excluded.{_validate_ident(c)}"
        for c in col_tuple
        if c != conflict_key
    )
    conflict_action = f"DO UPDATE SET {updates}" if updates else "DO NOTHING"
    sql = (
        f"INSERT INTO {table_sql} ({cols_sql}) VALUES ({placeholders}) "
        f"ON CONFLICT({key_sql}) {conflict_action}"
    )
    rows = [tuple(rec.get(c) for c in col_tuple) for rec in records]
    if not rows:
        return 0
    conn.executemany(sql, rows)
    conn.commit()
    return len(rows)


def query_sqlite_table(
    conn: sqlite3.Connection,
    table: str,
    *,
    where: Mapping[str, Any] | None = None,
    columns: Sequence[str] | None = None,
    limit: int | None = None,
    offset: int = 0,
) -> list[dict[str, Any]]:
    """Query a SQLite table with parameterized equality filters and pagination."""
    if offset < 0 or (limit is not None and limit < 0):
        raise ValueError("limit and offset must be non-negative")
    table_sql = _validate_ident(table)
    cols_sql = ", ".join(_validate_ident(c) for c in columns) if columns else "*"
    params: list[Any] = []
    sql = f"SELECT {cols_sql} FROM {table_sql}"
    if where:
        clauses: list[str] = []
        for col, val in where.items():
            col_sql = _validate_ident(col)
            if val is None:
                clauses.append(f"{col_sql} IS NULL")
            else:
                clauses.append(f"{col_sql} = ?")
                params.append(val)
        sql += " WHERE " + " AND ".join(clauses)
    if limit is not None:
        sql += " LIMIT ? OFFSET ?"
        params.extend((limit, offset))
    cursor = conn.execute(sql, params)
    col_names = [desc[0] for desc in cursor.description]
    return [dict(zip(col_names, row, strict=True)) for row in cursor.fetchall()]


@contextmanager
def sqlite_transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Execute SQLite operations inside an explicit transaction with rollback on error."""
    conn.execute("BEGIN")
    try:
        yield conn
    except BaseException:
        conn.rollback()
        raise
    else:
        conn.commit()


def table_exists(conn: sqlite3.Connection, table: str) -> bool:
    """Return True if ``table`` exists in ``conn``."""
    _validate_ident(table)
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table,),
    ).fetchone()
    return row is not None


def count_sqlite_rows(conn: sqlite3.Connection, table: str) -> int:
    """Return the exact row count of ``table``."""
    table_sql = _validate_ident(table)
    row = conn.execute(f"SELECT COUNT(*) FROM {table_sql}").fetchone()
    return int(row[0]) if row is not None else 0


def delete_sqlite_rows(
    conn: sqlite3.Connection,
    table: str,
    *,
    where: Mapping[str, Any],
) -> int:
    """Delete rows matching parameterized equality ``where`` filters and return count."""
    if not where:
        raise ValueError("where filter must not be empty")
    table_sql = _validate_ident(table)
    clauses: list[str] = []
    params: list[Any] = []
    for col, val in where.items():
        col_sql = _validate_ident(col)
        if val is None:
            clauses.append(f"{col_sql} IS NULL")
        else:
            clauses.append(f"{col_sql} = ?")
            params.append(val)
    cur = conn.execute(f"DELETE FROM {table_sql} WHERE {' AND '.join(clauses)}", params)
    conn.commit()
    return cur.rowcount


def drop_sqlite_table(
    conn: sqlite3.Connection,
    table: str,
    *,
    if_exists: bool = True,
) -> None:
    """Drop ``table`` from ``conn`` after validating the identifier."""
    table_sql = _validate_ident(table)
    exists_sql = "IF EXISTS " if if_exists else ""
    conn.execute(f"DROP TABLE {exists_sql}{table_sql}")
    conn.commit()
