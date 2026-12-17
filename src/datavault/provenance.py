"""Provenance verification and reviewable dataset manifest diffing."""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REQUIRED_PROVENANCE_FIELDS: tuple[str, ...] = (
    "source_url",
    "version",
    "retrieved_at",
    "sha256",
    "license",
    "attribution",
)


@dataclass(frozen=True)
class ManifestDiff:
    """Reviewable diff between two dataset manifest snapshots."""

    dataset: str
    version_changed: bool
    old_version: str | None
    new_version: str | None
    sha256_changed: bool
    old_sha256: str | None
    new_sha256: str | None
    record_count_delta: int | None

    @property
    def has_changes(self) -> bool:
        """Return True when version, hash, or record count changed."""
        return (
            self.version_changed
            or self.sha256_changed
            or (self.record_count_delta is not None and self.record_count_delta != 0)
        )


def compute_file_sha256(path: Path) -> str:
    """Compute the lowercase hex SHA-256 digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_provenance_record(
    manifest: Mapping[str, Any],
    *,
    artifact_path: Path | None = None,
) -> tuple[str, ...]:
    """Validate required provenance fields and optional artifact SHA-256.

    Returns a tuple of error messages (empty when valid).
    """
    errors: list[str] = []
    for field_name in REQUIRED_PROVENANCE_FIELDS:
        val = manifest.get(field_name)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"missing or empty provenance field: {field_name}")

    if artifact_path is not None:
        if not artifact_path.is_file():
            errors.append(f"artifact file not found: {artifact_path}")
        else:
            expected = manifest.get("sha256")
            actual = compute_file_sha256(artifact_path)
            if isinstance(expected, str) and expected.strip() and expected.lower() != actual:
                errors.append(
                    f"sha256 mismatch for {artifact_path.name}: expected {expected}, got {actual}"
                )

    return tuple(errors)


def diff_manifests(
    dataset: str,
    old_manifest: Mapping[str, Any],
    new_manifest: Mapping[str, Any],
) -> ManifestDiff:
    """Produce a reviewable diff between two dataset manifests."""
    old_ver = old_manifest.get("version")
    new_ver = new_manifest.get("version")
    old_sha = old_manifest.get("sha256")
    new_sha = new_manifest.get("sha256")
    old_count = old_manifest.get("record_count")
    new_count = new_manifest.get("record_count")
    delta = (
        int(new_count) - int(old_count)
        if isinstance(old_count, int) and isinstance(new_count, int)
        else None
    )
    return ManifestDiff(
        dataset=dataset,
        version_changed=old_ver != new_ver,
        old_version=str(old_ver) if old_ver is not None else None,
        new_version=str(new_ver) if new_ver is not None else None,
        sha256_changed=old_sha != new_sha,
        old_sha256=str(old_sha) if old_sha is not None else None,
        new_sha256=str(new_sha) if new_sha is not None else None,
        record_count_delta=delta,
    )


def build_provenance_manifest(
    *,
    source_url: str,
    version: str,
    retrieved_at: str,
    license: str,
    attribution: str,
    artifact_path: Path | None = None,
    sha256: str | None = None,
    record_count: int | None = None,
) -> dict[str, Any]:
    """Construct and validate a dataset provenance manifest dictionary."""
    resolved_sha = sha256 or (compute_file_sha256(artifact_path) if artifact_path else "")
    manifest: dict[str, Any] = {
        "source_url": source_url,
        "version": version,
        "retrieved_at": retrieved_at,
        "sha256": resolved_sha,
        "license": license,
        "attribution": attribution,
    }
    if record_count is not None:
        manifest["record_count"] = record_count
    errors = verify_provenance_record(manifest, artifact_path=artifact_path)
    if errors:
        raise ValueError("; ".join(errors))
    return manifest


def format_manifest_diff(diff: ManifestDiff) -> str:
    """Render a ``ManifestDiff`` into a human-readable review summary."""
    lines = [f"Dataset: {diff.dataset}"]
    if diff.version_changed:
        lines.append(f"  Version: {diff.old_version} -> {diff.new_version}")
    else:
        lines.append(f"  Version: {diff.new_version} (unchanged)")
    if diff.sha256_changed:
        lines.append(f"  SHA-256: {diff.old_sha256} -> {diff.new_sha256}")
    if diff.record_count_delta is not None:
        sign = "+" if diff.record_count_delta >= 0 else ""
        lines.append(f"  Record delta: {sign}{diff.record_count_delta}")
    return "\n".join(lines)
