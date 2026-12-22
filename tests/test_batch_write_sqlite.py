from __future__ import annotations

import sqlite3
from contextlib import closing

from datavault.batch_write import write_sqlite_batches
from datavault.db import read_sqlite_table


def test_write_sqlite_batches() -> None:
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)")
        rows = [{"id": i, "name": f"item-{i}"} for i in range(7)]
        count = write_sqlite_batches(conn, "items", rows, columns=("id", "name"), batch_size=3)
        assert count == 7
        assert len(read_sqlite_table(conn, "items")) == 7
