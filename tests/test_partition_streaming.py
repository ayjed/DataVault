from __future__ import annotations

from datavault.partition import chunk_records, round_robin_partition


def test_chunk_records_and_round_robin() -> None:
    rows = [{"i": i} for i in range(5)]
    chunks = list(chunk_records(rows, 2))
    assert len(chunks) == 3
    assert len(chunks[0]) == 2
    assert len(chunks[2]) == 1

    buckets = round_robin_partition(rows, 2)
    assert [r["i"] for r in buckets[0]] == [0, 2, 4]
    assert [r["i"] for r in buckets[1]] == [1, 3]
