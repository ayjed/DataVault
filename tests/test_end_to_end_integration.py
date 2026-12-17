from __future__ import annotations

import sqlite3

import datavault
from datavault.schema import Field, Schema


def test_end_to_end_pipeline_db_analytics_and_markdown() -> None:
    schema = Schema({"id": Field(int), "email": Field(str), "score": Field(float)})
    raw_rows = [
        {"id": 1, "email": "alice@example.com", "score": 10.0},
        {"id": 2, "email": "bob@example.com", "score": 20.0},
        {"id": 3, "email": "carol@example.com", "score": 30.0},
    ]

    validation_results = schema.validate_many(raw_rows, source="ingest.ndjson")
    assert all(r.is_valid for r in validation_results)

    processed = (
        datavault.Pipeline()
        .map(
            lambda r: {
                "id": r["id"],
                "email": datavault.pseudonymize_value(r["email"], salt="pepper"),
                "score": r["score"],
            }
        )
        .to_list(raw_rows)
    )

    conn = sqlite3.connect(":memory:")
    datavault.create_sqlite_table_from_schema(conn, "metrics", schema, primary_key="id")
    datavault.upsert_sqlite_table(
        conn,
        "metrics",
        processed,
        columns=("id", "email", "score"),
        conflict_key="id",
    )

    streamed = list(datavault.iter_sqlite_table(conn, "metrics", batch_size=2))
    summary = datavault.numeric_summary(streamed, field="score")
    assert summary.median == 20.0

    profile = datavault.profile_records(streamed)
    md = datavault.profile_to_markdown(profile)
    assert "## Dataset Profile (3 rows)" in md
    conn.close()
