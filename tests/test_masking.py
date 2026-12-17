"""Tests for data anonymization and masking."""

from __future__ import annotations

import pytest

from datavault.masking import mask_records, mask_value


def test_mask_records() -> None:
    rows = [{"id": 1, "email": "alice@example.com", "ssn": "123-45-6789", "secret": "xyz"}]
    masked = list(
        mask_records(
            rows,
            rules={"email": "partial_email", "ssn": "last4", "secret": "redact"},
        )
    )
    assert masked == [{"id": 1, "email": "a***@example.com", "ssn": "***6789", "secret": "***"}]
    assert rows[0]["secret"] == "xyz"
    assert len(mask_value("abc", "hash_sha256")) == 64

    with pytest.raises(ValueError, match="unsupported masking mode"):
        mask_value("x", "unknown")
