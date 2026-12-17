"""Tests for dataset quality and integrity validation."""

from __future__ import annotations

from datavault.quality import check_dataset_quality
from datavault.schema import Field, Schema


def test_check_dataset_quality_passes() -> None:
    schema = Schema({"id": Field(int, required=True), "name": Field(str, required=True)})
    rows = [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}]
    report = check_dataset_quality(
        rows,
        schema=schema,
        unique_keys=("id",),
        non_null_fields=("name",),
    )
    assert report.passed
    assert report.total_rows == 2
    assert report.valid_rows == 2
    assert report.issues == ()


def test_check_dataset_quality_detects_duplicates_nulls_and_schema_errors() -> None:
    schema = Schema({"id": Field(int, required=True), "name": Field(str, required=True)})
    rows = [
        {"id": 1, "name": "Alice"},
        {"id": 1, "name": None},
        {"id": "bad", "name": "Charlie"},
    ]
    report = check_dataset_quality(
        rows,
        schema=schema,
        unique_keys=("id",),
        non_null_fields=("name",),
    )
    assert not report.passed
    assert report.total_rows == 3
    assert report.valid_rows == 1
    assert report.duplicate_key_count == 1
    assert report.null_violations == 1
    assert report.schema_violations == 2
    codes = [issue.code for issue in report.issues]
    assert "duplicate_key" in codes
    assert "null_value" in codes
