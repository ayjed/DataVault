from __future__ import annotations

from pathlib import Path

from datavault.interchange import SourceRecord, iter_ndjson_with_meta


def test_iter_ndjson_with_meta_preserves_line_numbers(tmp_path: Path) -> None:
    path = tmp_path / "data.ndjson"
    path.write_text('{"id": 1}\n\n{"id": 2}\n', encoding="utf-8")

    records = list(iter_ndjson_with_meta(path))
    assert records == [
        SourceRecord(row_number=1, line_number=1, data={"id": 1}),
        SourceRecord(row_number=2, line_number=3, data={"id": 2}),
    ]
