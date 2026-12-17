"""End-to-end cross-module integration tests."""

from __future__ import annotations

from pathlib import Path

from datavault.contracts import DataContract
from datavault.infer import infer_schema
from datavault.pipeline import Pipeline
from datavault.reconcile import reconcile_datasets
from datavault.versioning import SnapshotStore


def test_e2e_infer_pipeline_contract_snapshot_reconcile(tmp_path: Path) -> None:
    raw_v1 = [
        {"id": 1, "name": "alice", "active": True},
        {"id": 1, "name": "alice", "active": True},
        {"id": 2, "name": "bob", "active": False},
    ]
    clean_v1 = (
        Pipeline()
        .deduplicate(keys=("id",))
        .map(lambda r: {**r, "name": str(r["name"]).title()})
        .to_list(raw_v1)
    )
    schema = infer_schema(clean_v1, name="Users")
    contract = DataContract(
        name="users",
        version="1.0.0",
        schema=schema,
        min_rows=2,
        unique_keys=("id",),
    )
    assert contract.enforce(clean_v1).passed

    store = SnapshotStore(tmp_path)
    store.save("v1", clean_v1)
    v2 = [{"id": 1, "name": "Alice", "active": True}, {"id": 2, "name": "Bobby", "active": True}]
    store.save("v2", v2)

    diff = reconcile_datasets(store.load("v1"), store.load("v2"), key="id")
    assert diff.unchanged_count == 1
    assert len(diff.changed) == 1
