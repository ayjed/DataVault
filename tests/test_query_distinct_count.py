from __future__ import annotations

from datavault.query import Predicate, count_records, distinct_values


def test_distinct_values_and_count_records() -> None:
    rows = [
        {"role": "admin", "active": True},
        {"role": "user", "active": True},
        {"role": "admin", "active": False},
        {"active": True},
    ]
    assert distinct_values(rows, "/role") == ("admin", "user")
    assert count_records(rows, Predicate("/active", "eq", True)) == 3
