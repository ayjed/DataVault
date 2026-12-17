from __future__ import annotations

from datavault.partition import hash_partition


def test_hash_partition_deterministic() -> None:
    rows = [{"tenant": "acme", "i": 1}, {"tenant": "acme", "i": 2}, {"tenant": "beta", "i": 3}]
    b1 = hash_partition(rows, key="tenant", num_buckets=4)
    b2 = hash_partition(rows, key="tenant", num_buckets=4)
    assert b1 == b2
    assert sum(len(b) for b in b1) == 3
    acme_buckets = [b for b in b1 if any(r["tenant"] == "acme" for r in b)]
    assert len(acme_buckets) == 1
