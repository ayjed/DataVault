from __future__ import annotations

from pathlib import Path

from datavault.interchange import count_ndjson_records


def test_count_ndjson_records(tmp_path: Path) -> None:
    p = tmp_path / "data.ndjson"
    p.write_text('{"id": 1}\n\n{"id": 2}\n{"id": 3}\n', encoding="utf-8")
    assert count_ndjson_records(p) == 3
