from __future__ import annotations

from datavault.sanitize import sanitize_csv_records, strip_control_chars


def test_strip_control_chars_and_sanitize_csv_records() -> None:
    assert strip_control_chars("hello\x00\x07\nworld\t!") == "hello\nworld\t!"
    rows = [{"formula": "=SUM(A1:A2)", "ok": "safe"}]
    assert list(sanitize_csv_records(rows)) == [{"formula": "'=SUM(A1:A2)", "ok": "safe"}]
