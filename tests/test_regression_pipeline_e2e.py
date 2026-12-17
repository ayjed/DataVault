from __future__ import annotations

import sqlite3
from pathlib import Path

import datavault


def test_regression_pipeline_e2e(tmp_path: Path) -> None:
    raw = [
        {"id": "1", "country": "US", "amount": "10.0"},
        {"id": "2", "country": "GB", "amount": "20.0"},
        {"id": "3", "country": "US", "amount": "30.0"},
    ]
    coerced = list(datavault.coerce_stream(raw, types={"id": int, "amount": float}))
    schema = datavault.infer_schema_with_constraints(coerced, name="Order")
    openapi_doc = datavault.to_openapi_schema(schema)
    assert "Order" in openapi_doc["components"]["schemas"]

    excluded = [{"id": 2}]
    filtered = list(datavault.anti_join(coerced, excluded, on="id"))
    assert datavault.rollup_counts(filtered, field="country") == {"US": 2}

    conn = sqlite3.connect(":memory:")
    datavault.create_sqlite_table_from_schema(conn, "orders", schema, primary_key="id")
    with datavault.sqlite_transaction(conn):
        datavault.upsert_sqlite_table(
            conn,
            "orders",
            filtered,
            columns=("id", "country", "amount"),
            conflict_key="id",
        )
    assert datavault.count_sqlite_rows(conn, "orders") == 2
    conn.close()

    store = datavault.SnapshotStore(tmp_path / "snaps")
    snap = store.save("v1", filtered)
    assert store.verify("v1", snap.sha256) is True

    audit = datavault.AuditLog()
    audit.record(actor="pipeline", action="save", target="orders", row_count=2)
    assert audit.to_ndjson(tmp_path / "audit.ndjson") == 1
