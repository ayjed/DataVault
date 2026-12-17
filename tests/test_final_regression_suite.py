from __future__ import annotations

import sqlite3

import datavault
from datavault.schema import Field, Schema


def test_final_regression_suite() -> None:
    schema_doc = {
        "type": "object",
        "properties": {"id": {"type": "integer"}, "phone": {"type": "string"}},
        "required": ["id", "phone"],
    }
    raw = [
        {"id": 1, "phone": "+1-555-111-2222"},
        {"id": 2, "phone": "+1-555-333-4444"},
    ]
    for row in raw:
        datavault.assert_json_safe(row)
        assert datavault.validate_json_schema_flag(schema_doc, row) == {"valid": True}

    masked = [{"id": r["id"], "phone": datavault.mask_phone(r["phone"])} for r in raw]
    digest = datavault.dataset_hash(masked)
    assert len(digest) == 64

    conn = sqlite3.connect(":memory:")
    schema = Schema({"id": Field(int), "phone": Field(str)})
    datavault.create_sqlite_table_from_schema(conn, "contacts", schema, primary_key="id")
    datavault.upsert_sqlite_batches(
        conn, "contacts", masked, columns=("id", "phone"), conflict_key="id"
    )
    events = datavault.compute_cdc_events(masked, masked[:1], key="id")
    datavault.apply_cdc_to_sqlite(conn, "contacts", events, key_col="id", columns=("id", "phone"))
    assert datavault.count_sqlite_rows(conn, "contacts") == 1
    conn.close()

    contract = datavault.DataContract("contacts", "1.0", schema)
    md = datavault.contract_to_markdown(contract.enforce(masked[:1]))
    assert "PASS" in md
