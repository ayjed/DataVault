from __future__ import annotations

from datavault.summary import numeric_fields


def test_numeric_fields() -> None:
    rows = [
        {"id": 1, "name": "a", "active": True, "score": 9.5},
        {"id": 2, "name": "b", "active": False, "score": None},
    ]
    assert numeric_fields(rows) == ("id", "score")
