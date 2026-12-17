from __future__ import annotations

from pathlib import Path

from datavault.versioning import SnapshotStore


def test_snapshot_verify_and_diff_versions(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path)
    info1 = store.save("v1", [{"id": 1, "val": "a"}, {"id": 2, "val": "b"}])
    store.save("v2", [{"id": 1, "val": "a2"}, {"id": 3, "val": "c"}])

    assert store.verify("v1", info1.sha256) is True
    assert store.verify("v1", "0" * 64) is False

    diff = store.diff_versions("v1", "v2", key="id")
    assert diff.is_identical is False
    assert len(diff.changed) == 1
