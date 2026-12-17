from __future__ import annotations

from pathlib import Path

import pytest

from datavault.provenance import build_provenance_manifest


def test_build_provenance_manifest(tmp_path: Path) -> None:
    artifact = tmp_path / "data.csv"
    artifact.write_text("id,name\n1,Alice\n", encoding="utf-8")

    manifest = build_provenance_manifest(
        source_url="https://example.com/data.csv",
        version="2026-12-17",
        retrieved_at="2026-12-17",
        license="CC0-1.0",
        attribution="Example Org",
        artifact_path=artifact,
        record_count=1,
    )
    assert manifest["record_count"] == 1
    assert len(manifest["sha256"]) == 64

    with pytest.raises(ValueError):
        build_provenance_manifest(
            source_url="https://example.com/data.csv",
            version="2026-12-17",
            retrieved_at="2026-12-17",
            license="",
            attribution="Example Org",
            artifact_path=artifact,
        )
