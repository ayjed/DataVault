from __future__ import annotations

from datavault.normalize import normalize_record_fields


def test_normalize_record_fields() -> None:
    rec = {"name": "  Alice  ", "code": " US ", "age": 30}
    out = normalize_record_fields(rec, fields=("name", "code"), strip=True, casefold=True)
    assert out == {"name": "alice", "code": "us", "age": 30}
    assert rec["name"] == "  Alice  "
