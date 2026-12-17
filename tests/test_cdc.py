"""Tests for incremental watermark change detection."""

from __future__ import annotations

from datavault.cdc import extract_incremental


def test_extract_incremental() -> None:
    rows = [
        {"id": 1, "updated_at": "2026-01-01"},
        {"id": 2, "updated_at": "2026-01-03"},
        {"id": 3, "updated_at": "2026-01-02"},
    ]
    batch = extract_incremental(rows, watermark_field="updated_at", last_watermark="2026-01-01")
    assert [r["id"] for r in batch.records] == [2, 3]
    assert batch.next_watermark == "2026-01-03"
