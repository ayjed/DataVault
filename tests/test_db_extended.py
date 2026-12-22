from __future__ import annotations

import sqlite3
from contextlib import closing

from datavault.db import (
    create_sqlite_table_from_schema,
    iter_sqlite_table,
    query_sqlite_table,
    upsert_sqlite_table,
)
from datavault.schema import Field, Schema


def test_sqlite_schema_stream_upsert_and_query() -> None:
    schema = Schema({"id": Field(int), "name": Field(str), "score": Field(float)})
    with closing(sqlite3.connect(":memory:")) as conn:
        create_sqlite_table_from_schema(conn, "users", schema, primary_key="id")

        inserted = upsert_sqlite_table(
            conn,
            "users",
            [{"id": 1, "name": "Alice", "score": 9.5}, {"id": 2, "name": "Bob", "score": 7.0}],
            columns=("id", "name", "score"),
            conflict_key="id",
        )
        assert inserted == 2

        upsert_sqlite_table(
            conn,
            "users",
            [{"id": 2, "name": "Bobby", "score": 8.0}],
            columns=("id", "name", "score"),
            conflict_key="id",
        )

        streamed = list(iter_sqlite_table(conn, "users", batch_size=1))
        assert len(streamed) == 2
        assert streamed[1]["name"] == "Bobby"

        filtered = query_sqlite_table(conn, "users", where={"name": "Alice"}, limit=10, offset=0)
        assert filtered == [{"id": 1, "name": "Alice", "score": 9.5}]
