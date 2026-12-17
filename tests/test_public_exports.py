"""Tests for top-level datavault public API exports."""

from __future__ import annotations

import datavault


def test_public_exports_present() -> None:
    expected = [
        "DataContract",
        "LineageGraph",
        "Pipeline",
        "SchemaMigrator",
        "SnapshotStore",
        "check_dataset_quality",
        "format_compatibility_report",
        "infer_schema",
        "locale_fallback_chain",
        "profile_records",
        "reconcile_datasets",
        "summarize_dataset",
        "validate_foreign_keys",
    ]
    for name in expected:
        assert hasattr(datavault, name), f"missing export: {name}"
