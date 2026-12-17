"""Streaming file checksum verification."""

from __future__ import annotations

import hashlib
from pathlib import Path


def stream_sha256(path: Path, *, chunk_size: int = 65536) -> str:
    """Compute SHA-256 hex digest of ``path`` in bounded-memory chunks."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_checksum(path: Path, expected_sha256: str) -> bool:
    """Return True when ``path`` matches ``expected_sha256`` (case-insensitive)."""
    return stream_sha256(path).lower() == expected_sha256.strip().lower()
