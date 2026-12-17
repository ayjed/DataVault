"""Additional coverage tests for datavault.interchange."""

from __future__ import annotations

from pathlib import Path

from datavault.interchange import iter_ndjson, write_ndjson


def test_ndjson_roundtrip(tmp_path: Path) -> None:
    target = tmp_path / "records.ndjson"
    rows = [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}]
    write_ndjson(rows, target)
    assert list(iter_ndjson(target)) == rows
