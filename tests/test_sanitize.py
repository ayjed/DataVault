"""Tests for CSV formula-injection sanitization."""

from __future__ import annotations

from datavault.sanitize import escape_csv_formula, sanitize_csv_record


def test_sanitize_csv_record() -> None:
    assert escape_csv_formula("=SUM(A1:A2)") == "'=SUM(A1:A2)"
    assert escape_csv_formula("normal") == "normal"
    assert sanitize_csv_record({"a": "+1", "b": 42}) == {"a": "'+1", "b": 42}
