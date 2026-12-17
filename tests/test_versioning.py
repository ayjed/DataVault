"""Tests for dataset versioning and snapshot management."""

from __future__ import annotations

from pathlib import Path

from datavault.versioning import SnapshotStore


def test_snapshot_store_save_load_list(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path)
    rows = [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}]
    info = store.save("v1", rows)
    assert info.version == "v1"
    assert info.row_count == 2
    assert len(info.sha256) == 64
    assert store.list_versions() == ["v1"]
    assert store.load("v1") == rows
