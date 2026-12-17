"""Tests for streaming file checksum verification."""

from __future__ import annotations

from pathlib import Path

from datavault.checksum import stream_sha256, verify_checksum


def test_stream_sha256_and_verify(tmp_path: Path) -> None:
    target = tmp_path / "data.txt"
    target.write_text("hello datavault\n", encoding="utf-8")
    digest = stream_sha256(target)
    assert verify_checksum(target, digest.upper())
    assert not verify_checksum(target, "0" * 64)
