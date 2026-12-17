from __future__ import annotations

from pathlib import Path

from datavault.versioning import SnapshotStore


def test_snapshot_latest_and_delete(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path)
    assert store.latest_version() is None
    store.save("v1", [{"id": 1}])
    store.save("v2", [{"id": 2}])
    assert store.latest_version() == "v2"
    assert store.delete_version("v1") is True
    assert store.delete_version("v1") is False
    assert store.list_versions() == ["v2"]
