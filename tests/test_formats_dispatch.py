from __future__ import annotations

from pathlib import Path

import pytest

from datavault.formats import detect_format, read_records, write_records


def test_detect_read_and_write_records(tmp_path: Path) -> None:
    rows = [{"id": "1", "name": "Alice"}, {"id": "2", "name": "Bob"}]
    for ext in (".json", ".ndjson", ".csv", ".tsv"):
        p = tmp_path / f"data{ext}"
        assert detect_format(p) == ext.lstrip(".")
        write_records(rows, p)
        loaded = read_records(p)
        assert loaded == rows

    with pytest.raises(ValueError):
        detect_format("data.parquet")
