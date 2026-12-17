"""Tests for chunked NDJSON writer."""

from __future__ import annotations

from pathlib import Path

from datavault.batch_write import write_ndjson_chunks


def test_write_ndjson_chunks(tmp_path: Path) -> None:
    rows = [{"id": i} for i in range(5)]
    files = write_ndjson_chunks(rows, tmp_path, chunk_size=2)
    assert len(files) == 3
    assert files[0].read_text(encoding="utf-8").splitlines() == ['{"id":0}', '{"id":1}']
    assert files[2].read_text(encoding="utf-8").splitlines() == ['{"id":4}']
