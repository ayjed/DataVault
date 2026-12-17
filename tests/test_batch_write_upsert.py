from __future__ import annotations

import sqlite3

from datavault.batch_write import upsert_sqlite_batches
from datavault.db import read_sqlite_table


def test_upsert_sqlite_batches() -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, val TEXT)")
    rows = [{"id": 1, "val": "a"}, {"id": 2, "val": "b"}, {"id": 1, "val": "a2"}]
    count = upsert_sqlite_batches(
        conn, "items", rows, columns=("id", "val"), conflict_key="id", batch_size=2
    )
    assert count == 3
    assert read_sqlite_table(conn, "items") == [{"id": 1, "val": "a2"}, {"id": 2, "val": "b"}]
    conn.close()
