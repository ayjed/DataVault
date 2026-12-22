"""Tests for Pipeline.to_ndjson and Pipeline.to_sqlite sinks."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path

from datavault.db import read_sqlite_table
from datavault.pipeline import Pipeline


def test_pipeline_sinks(tmp_path: Path) -> None:
    rows = [{"id": 1, "name": "alice"}, {"id": 2, "name": "bob"}]
    pipe = Pipeline().map(lambda r: {**r, "name": str(r["name"]).upper()})

    ndjson_path = tmp_path / "out.ndjson"
    assert pipe.to_ndjson(rows, ndjson_path) == 2
    assert len(ndjson_path.read_text(encoding="utf-8").splitlines()) == 2

    with closing(sqlite3.connect(":memory:")) as conn:
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
        assert pipe.to_sqlite(rows, conn, "users", columns=("id", "name")) == 2
        assert read_sqlite_table(conn, "users") == [
            {"id": 1, "name": "ALICE"},
            {"id": 2, "name": "BOB"},
        ]
