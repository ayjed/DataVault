"""Additional edge-case tests for datavault.compatibility."""

from __future__ import annotations

from datavault.compatibility import compare_schemas
from datavault.schema import Field, Schema


def test_compare_schemas_breaking_and_safe() -> None:
    v1 = Schema({"id": Field(int, required=True), "name": Field(str, required=True)})
    v2_safe = Schema(
        {
            "id": Field(int, required=True),
            "name": Field(str, required=True),
            "note": Field(str, required=False),
        }
    )
    safe_report = compare_schemas(v1, v2_safe)
    assert not any(c.breaking for c in safe_report)

    v2_breaking = Schema({"id": Field(int, required=True)})
    breaking_report = compare_schemas(v1, v2_breaking)
    assert any(c.breaking for c in breaking_report)
