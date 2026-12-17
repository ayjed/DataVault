from __future__ import annotations

import pytest

from datavault.retry import retry_with_backoff


def test_retry_with_backoff() -> None:
    attempts = 0

    def flaky() -> str:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise RuntimeError("transient")
        return "ok"

    assert retry_with_backoff(flaky, max_attempts=3, base_delay=0.0) == "ok"
    assert attempts == 3

    with pytest.raises(ValueError):
        retry_with_backoff(flaky, max_attempts=0)
