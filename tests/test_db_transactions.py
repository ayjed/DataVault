from __future__ import annotations

import sqlite3

import pytest

from datavault.db import count_sqlite_rows, sqlite_transaction, table_exists


def test_sqlite_transaction_rollback_and_helpers() -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)")
    assert table_exists(conn, "items") is True
    assert table_exists(conn, "missing") is False

    with sqlite_transaction(conn):
        conn.execute("INSERT INTO items (id, name) VALUES (1, 'ok')")
    assert count_sqlite_rows(conn, "items") == 1

    with pytest.raises(RuntimeError):
        with sqlite_transaction(conn):
            conn.execute("INSERT INTO items (id, name) VALUES (2, 'rolled_back')")
            raise RuntimeError("boom")
    assert count_sqlite_rows(conn, "items") == 1
    conn.close()
