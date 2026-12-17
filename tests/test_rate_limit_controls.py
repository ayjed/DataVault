from __future__ import annotations

from datavault.rate_limit import TokenBucket


def test_token_bucket_available_and_reset() -> None:
    bucket = TokenBucket(rate_per_sec=10.0, capacity=2.0)
    assert bucket.allow(1.5) is True
    assert bucket.available() < 1.0
    bucket.reset()
    assert bucket.available() == 2.0
