"""Tests for TokenBucket rate limiter."""

from __future__ import annotations

from datavault.rate_limit import TokenBucket


def test_token_bucket() -> None:
    bucket = TokenBucket(rate_per_sec=10.0, capacity=2.0)
    assert bucket.allow(1.0) is True
    assert bucket.allow(1.0) is True
    assert bucket.allow(1.0) is False
