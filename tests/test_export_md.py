"""Tests for Markdown table exporter."""

from __future__ import annotations

from datavault.export_md import records_to_markdown


def test_records_to_markdown() -> None:
    md = records_to_markdown([{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob|Jr"}])
    lines = md.splitlines()
    assert lines[0] == "| id | name |"
    assert lines[1] == "| --- | --- |"
    assert lines[2] == "| 1 | Alice |"
    assert lines[3] == "| 2 | Bob\\|Jr |"
    assert records_to_markdown([]) == ""
