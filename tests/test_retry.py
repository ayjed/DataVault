"""Tests for bounded retry_call helper."""

from __future__ import annotations

import pytest

from datavault.retry import retry_call, retry_with_backoff


def test_retry_call_succeeds_exhausts_and_sleeps(monkeypatch: pytest.MonkeyPatch) -> None:
    sleeps: list[float] = []
    monkeypatch.setattr("datavault.retry.time.sleep", sleeps.append)

    attempts = {"n": 0}

    def flaky() -> str:
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise RuntimeError("transient")
        return "ok"

    assert retry_call(flaky, max_attempts=3, delay_seconds=0.25) == "ok"
    assert attempts["n"] == 3
    assert sleeps == [0.25, 0.25]

    with pytest.raises(RuntimeError, match="transient"):
        retry_call(lambda: (_ for _ in ()).throw(RuntimeError("transient")), max_attempts=2)

    with pytest.raises(ValueError, match="max_attempts"):
        retry_call(lambda: "ok", max_attempts=0)


def test_retry_with_backoff_sleep_cap_and_validation(monkeypatch: pytest.MonkeyPatch) -> None:
    sleeps: list[float] = []
    monkeypatch.setattr("datavault.retry.time.sleep", sleeps.append)

    attempts = 0

    def flaky() -> str:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise RuntimeError("transient")
        return "ok"

    assert retry_with_backoff(flaky, max_attempts=3, base_delay=0.0) == "ok"
    assert attempts == 3
    assert sleeps == []

    with pytest.raises(RuntimeError, match="always"):
        retry_with_backoff(
            lambda: (_ for _ in ()).throw(RuntimeError("always")),
            max_attempts=4,
            base_delay=0.1,
            backoff_factor=3.0,
            max_delay=0.5,
        )
    assert sleeps == [pytest.approx(0.1), pytest.approx(0.3), pytest.approx(0.5)]

    with pytest.raises(ValueError, match="max_attempts"):
        retry_with_backoff(flaky, max_attempts=0)
    with pytest.raises(ValueError, match="invalid backoff"):
        retry_with_backoff(flaky, base_delay=-1.0)
    with pytest.raises(ValueError, match="invalid backoff"):
        retry_with_backoff(flaky, max_delay=-1.0)
    with pytest.raises(ValueError, match="invalid backoff"):
        retry_with_backoff(flaky, backoff_factor=0.5)
