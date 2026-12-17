from __future__ import annotations

from pathlib import Path

import pytest

from datavault.checksum import require_checksum, sha256_bytes, verify_sha256_bytes


def test_checksum_bytes_and_require(tmp_path: Path) -> None:
    digest = sha256_bytes(b"hello")
    assert verify_sha256_bytes(b"hello", digest) is True
    assert verify_sha256_bytes(b"hello", "0" * 64) is False

    p = tmp_path / "f.bin"
    p.write_bytes(b"hello")
    require_checksum(p, digest)
    with pytest.raises(ValueError):
        require_checksum(p, "0" * 64)
