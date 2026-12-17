from __future__ import annotations

import sqlite3

import pytest

from datavault.db import count_sqlite_rows, delete_sqlite_rows, drop_sqlite_table, table_exists


def test_delete_sqlite_rows_and_drop_table() -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, tag TEXT)")
    conn.execute("INSERT INTO items (id, tag) VALUES (1, 'a'), (2, 'b'), (3, NULL)")

    assert delete_sqlite_rows(conn, "items", where={"tag": "a"}) == 1
    assert delete_sqlite_rows(conn, "items", where={"tag": None}) == 1
    assert count_sqlite_rows(conn, "items") == 1

    with pytest.raises(ValueError):
        delete_sqlite_rows(conn, "items", where={})

    drop_sqlite_table(conn, "items")
    assert table_exists(conn, "items") is False
    conn.close()
