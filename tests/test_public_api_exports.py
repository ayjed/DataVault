"""Public API export contract tests for top-level datavault."""

from __future__ import annotations

import datavault

_CORE_EXPORTS = (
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
)


def test_core_public_exports_present() -> None:
    for name in _CORE_EXPORTS:
        assert name in datavault.__all__, f"missing from __all__: {name}"
        assert hasattr(datavault, name), f"missing export: {name}"


def test_all_public_exports_are_resolvable() -> None:
    for name in datavault.__all__:
        assert hasattr(datavault, name), f"missing export: {name}"
