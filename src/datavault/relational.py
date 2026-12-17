"""Relational foreign-key integrity validation."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from datavault.db import _validate_ident


@dataclass(frozen=True)
class ForeignKeyViolation:
    """Single referential integrity violation."""

    row_index: int
    fk_value: tuple[Any, ...]
    message: str


def validate_foreign_keys(
    child_records: Iterable[Mapping[str, Any]],
    parent_records: Iterable[Mapping[str, Any]],
    *,
    fk: str | Sequence[str],
    pk: str | Sequence[str],
    allow_null: bool = True,
) -> tuple[ForeignKeyViolation, ...]:
    """Validate that every non-null ``fk`` in ``child_records`` exists in ``parent_records``."""
    fk_cols = (fk,) if isinstance(fk, str) else tuple(fk)
    pk_cols = (pk,) if isinstance(pk, str) else tuple(pk)
    if len(fk_cols) != len(pk_cols):
        raise ValueError("fk and pk must have the same number of columns")

    parent_keys = {tuple(p.get(c) for c in pk_cols) for p in parent_records}
    violations: list[ForeignKeyViolation] = []

    for idx, child in enumerate(child_records):
        val = tuple(child.get(c) for c in fk_cols)
        if allow_null and all(v is None for v in val):
            continue
        if val not in parent_keys:
            violations.append(
                ForeignKeyViolation(
                    row_index=idx,
                    fk_value=val,
                    message=f"foreign key {val!r} not found in parent records",
                )
            )
    return tuple(violations)


def validate_sqlite_foreign_keys(
    conn: sqlite3.Connection,
    *,
    child_table: str,
    child_col: str,
    parent_table: str,
    parent_col: str,
    allow_null: bool = True,
) -> tuple[ForeignKeyViolation, ...]:
    """Check referential integrity between two SQLite tables using a LEFT JOIN query."""
    c_tbl = _validate_ident(child_table)
    c_col = _validate_ident(child_col)
    p_tbl = _validate_ident(parent_table)
    p_col = _validate_ident(parent_col)
    null_filter = f"c.{c_col} IS NOT NULL AND " if allow_null else ""
    sql = (
        f"SELECT c.rowid, c.{c_col} FROM {c_tbl} c "
        f"LEFT JOIN {p_tbl} p ON c.{c_col} = p.{p_col} "
        f"WHERE {null_filter}p.{p_col} IS NULL"
    )
    rows = conn.execute(sql).fetchall()
    return tuple(
        ForeignKeyViolation(
            row_index=int(rowid),
            fk_value=(fk_val,),
            message=f"foreign key {(fk_val,)!r} not found in {parent_table}.{parent_col}",
        )
        for rowid, fk_val in rows
    )


def index_parent_keys(
    records: Iterable[Mapping[str, Any]],
    *,
    pk: str | Sequence[str],
) -> frozenset[tuple[Any, ...]]:
    """Build an immutable key index from ``records`` for repeated FK checks."""
    pk_cols = (pk,) if isinstance(pk, str) else tuple(pk)
    if not pk_cols:
        raise ValueError("pk must not be empty")
    return frozenset(tuple(rec.get(c) for c in pk_cols) for rec in records)
