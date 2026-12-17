"""Tests for bounded retry_call helper."""

from __future__ import annotations

import pytest

from datavault.retry import retry_call


def test_retry_call_succeeds_and_exhausts() -> None:
    attempts = {"n": 0}

    def flaky() -> str:
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise RuntimeError("transient")
        return "ok"

    assert retry_call(flaky, max_attempts=3) == "ok"
    assert attempts["n"] == 3

    with pytest.raises(RuntimeError, match="transient"):
        retry_call(lambda: (_ for _ in ()).throw(RuntimeError("transient")), max_attempts=2)
