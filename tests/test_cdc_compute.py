from __future__ import annotations

import sqlite3

from datavault.cdc import apply_cdc_to_sqlite, compute_cdc_events
from datavault.db import read_sqlite_table


def test_compute_and_apply_cdc_events() -> None:
    before = [{"id": 1, "v": "a"}, {"id": 2, "v": "b"}]
    after = [{"id": 1, "v": "a2"}, {"id": 3, "v": "c"}]
    events = compute_cdc_events(before, after, key="id")

    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, v TEXT)")
    conn.execute("INSERT INTO t (id, v) VALUES (1, 'a'), (2, 'b')")
    apply_cdc_to_sqlite(conn, "t", events, key_col="id", columns=("id", "v"))
    assert read_sqlite_table(conn, "t") == [{"id": 1, "v": "a2"}, {"id": 3, "v": "c"}]
    conn.close()
