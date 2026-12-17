"""Tests for schema compatibility report formatting."""

from __future__ import annotations

from datavault.compatibility import compare_schemas, format_compatibility_report
from datavault.schema import Field, Schema


def test_format_compatibility_report() -> None:
    v1 = Schema({"id": Field(int, required=True), "name": Field(str, required=True)})
    assert format_compatibility_report(compare_schemas(v1, v1)) == "No schema changes."

    v2 = Schema({"id": Field(int, required=True), "note": Field(str, required=False)})
    report = format_compatibility_report(compare_schemas(v1, v2))
    assert "Breaking changes (1):" in report
    assert "Non-breaking changes (1):" in report
