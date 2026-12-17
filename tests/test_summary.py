"""Tests for high-level dataset summary."""

from __future__ import annotations

from datavault.summary import summarize_dataset


def test_summarize_dataset() -> None:
    rows = [{"id": 1, "name": "Alice"}, {"id": 2, "name": None}]
    summary = summarize_dataset(rows, name="Users")
    assert summary["name"] == "Users"
    assert summary["row_count"] == 2
    assert summary["fields"]["id"]["type"] == "int"
    assert summary["fields"]["name"]["nullable"] is True
    assert summary["fields"]["name"]["null_count"] == 1
