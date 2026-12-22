from __future__ import annotations

import sqlite3
from contextlib import closing

from datavault.relational import validate_sqlite_foreign_keys


def test_validate_sqlite_foreign_keys() -> None:
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY)")
        conn.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER)")
        conn.execute("INSERT INTO users (id) VALUES (1), (2)")
        conn.execute("INSERT INTO orders (id, user_id) VALUES (10, 1), (11, 99), (12, NULL)")

        violations = validate_sqlite_foreign_keys(
            conn,
            child_table="orders",
            child_col="user_id",
            parent_table="users",
            parent_col="id",
        )
        assert len(violations) == 1
        assert violations[0].fk_value == (99,)
