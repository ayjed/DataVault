"""Streaming file checksum verification."""

from __future__ import annotations

import hashlib
import hmac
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
    return hmac.compare_digest(stream_sha256(path).lower(), expected_sha256.strip().lower())


def sha256_bytes(data: bytes) -> str:
    """Return lowercase SHA-256 hex digest of ``data``."""
    return hashlib.sha256(data).hexdigest()


def verify_sha256_bytes(data: bytes, expected_sha256: str) -> bool:
    """Return True when ``data`` matches ``expected_sha256`` using constant-time compare."""
    return hmac.compare_digest(sha256_bytes(data), expected_sha256.strip().lower())


def require_checksum(path: Path, expected_sha256: str) -> None:
    """Raise ``ValueError`` if ``path`` does not match ``expected_sha256``."""
    if not verify_checksum(path, expected_sha256):
        raise ValueError(f"checksum mismatch for {path}")
