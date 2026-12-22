"""Tests for SQLite interoperability."""

from __future__ import annotations

import sqlite3
from contextlib import closing

import pytest

from datavault.db import read_sqlite_table, write_sqlite_table


def test_sqlite_roundtrip_and_identifier_guard() -> None:
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
        inserted = write_sqlite_table(
            conn,
            "users",
            [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}],
            columns=("id", "name"),
        )
        assert inserted == 2
        assert read_sqlite_table(conn, "users") == [
            {"id": 1, "name": "Alice"},
            {"id": 2, "name": "Bob"},
        ]

        with pytest.raises(ValueError, match="invalid SQL identifier"):
            read_sqlite_table(conn, "users; DROP TABLE users")
