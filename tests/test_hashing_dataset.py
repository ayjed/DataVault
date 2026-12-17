from __future__ import annotations

from datavault.hashing import dataset_hash


def test_dataset_hash_deterministic() -> None:
    rows1 = [{"id": 1, "val": "a"}, {"id": 2, "val": "b"}]
    rows2 = [{"id": 1, "val": "a", "extra": 9}, {"id": 2, "val": "b", "extra": 8}]
    assert dataset_hash(rows1, fields=("id", "val")) == dataset_hash(rows2, fields=("id", "val"))
    assert dataset_hash(rows1) != dataset_hash(list(reversed(rows1)))
