"""Deterministic token-bucket rate limiter for optional network/API adapters."""

from __future__ import annotations

import time


class TokenBucket:
    """In-memory token-bucket rate limiter."""

    def __init__(self, rate_per_sec: float, capacity: float) -> None:
        if rate_per_sec <= 0 or capacity <= 0:
            raise ValueError("rate_per_sec and capacity must be positive")
        self._rate = float(rate_per_sec)
        self._capacity = float(capacity)
        self._tokens = float(capacity)
        self._last = time.monotonic()

    def allow(self, tokens: float = 1.0) -> bool:
        """Return True and consume ``tokens`` if available, else False."""
        now = time.monotonic()
        elapsed = max(0.0, now - self._last)
        self._last = now
        self._tokens = min(self._capacity, self._tokens + elapsed * self._rate)
        if self._tokens >= tokens:
            self._tokens -= tokens
            return True
        return False

    def available(self) -> float:
        """Return the current number of available tokens without consuming any."""
        now = time.monotonic()
        elapsed = max(0.0, now - self._last)
        self._last = now
        self._tokens = min(self._capacity, self._tokens + elapsed * self._rate)
        return self._tokens

    def reset(self) -> None:
        """Refill the bucket to full capacity."""
        self._tokens = self._capacity
        self._last = time.monotonic()
