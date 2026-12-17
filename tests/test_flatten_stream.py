from __future__ import annotations

from datavault.flatten import flatten_records, unflatten_records


def test_flatten_and_unflatten_records_stream() -> None:
    rows = [{"id": 1, "user": {"name": "Alice", "addr": {"city": "NYC"}}}]
    flat = list(flatten_records(rows))
    assert flat == [{"id": 1, "user.name": "Alice", "user.addr.city": "NYC"}]
    assert list(unflatten_records(flat)) == rows
