"""Tests for dataset provenance verification and manifest diffing."""

from __future__ import annotations

from pathlib import Path

from datavault.provenance import (
    compute_file_sha256,
    diff_manifests,
    verify_provenance_record,
)


def test_verify_provenance_record_and_sha256(tmp_path: Path) -> None:
    artifact = tmp_path / "sample.json"
    artifact.write_text('{"ok": true}\n', encoding="utf-8")
    digest = compute_file_sha256(artifact)

    manifest = {
        "source_url": "https://example.org/data-1.0.json",
        "version": "1.0.0",
        "retrieved_at": "2026-12-17",
        "sha256": digest,
        "license": "CC0-1.0",
        "attribution": "Example Org",
        "record_count": 1,
    }
    assert verify_provenance_record(manifest, artifact_path=artifact) == ()

    bad_manifest = dict(manifest, sha256="0" * 64)
    errors = verify_provenance_record(bad_manifest, artifact_path=artifact)
    assert len(errors) == 1
    assert "sha256 mismatch" in errors[0]


def test_verify_provenance_missing_fields() -> None:
    errors = verify_provenance_record({"version": "1.0"})
    assert len(errors) == 5


def test_diff_manifests() -> None:
    old = {"version": "45.0", "sha256": "aaa", "record_count": 100}
    new = {"version": "46.0", "sha256": "bbb", "record_count": 105}
    diff = diff_manifests("cldr", old, new)
    assert diff.has_changes
    assert diff.version_changed
    assert diff.sha256_changed
    assert diff.record_count_delta == 5
