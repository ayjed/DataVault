from __future__ import annotations

import sqlite3
from contextlib import closing

from datavault.cdc import apply_cdc_to_sqlite
from datavault.db import read_sqlite_table


def test_apply_cdc_to_sqlite() -> None:
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, val TEXT)")
        events = [
            {"op": "insert", "id": 1, "val": "a"},
            {"op": "insert", "id": 2, "val": "b"},
            {"op": "update", "id": 1, "val": "a2"},
            {"op": "delete", "id": 2},
        ]
        stats = apply_cdc_to_sqlite(conn, "items", events, key_col="id", columns=("id", "val"))
        assert stats == {"upserted": 3, "deleted": 1}
        assert read_sqlite_table(conn, "items") == [{"id": 1, "val": "a2"}]
