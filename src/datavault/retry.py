"""Deterministic bounded retry helper for I/O and optional network calls."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


def retry_call(
    fn: Callable[[], T],
    *,
    max_attempts: int = 3,
    delay_seconds: float = 0.0,
    exceptions: tuple[type[BaseException], ...] = (Exception,),
) -> T:
    """Call ``fn`` up to ``max_attempts`` times on ``exceptions``."""
    if max_attempts < 1:
        raise ValueError("max_attempts must be >= 1")
    last_exc: BaseException | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            return fn()
        except exceptions as exc:
            last_exc = exc
            if attempt < max_attempts and delay_seconds > 0:
                time.sleep(delay_seconds)
    assert last_exc is not None
    raise last_exc


def retry_with_backoff(
    fn: Callable[[], T],
    *,
    max_attempts: int = 3,
    base_delay: float = 0.05,
    max_delay: float = 5.0,
    backoff_factor: float = 2.0,
    exceptions: tuple[type[BaseException], ...] = (Exception,),
) -> T:
    """Call ``fn`` up to ``max_attempts`` times with capped exponential backoff."""
    if max_attempts < 1:
        raise ValueError("max_attempts must be >= 1")
    if base_delay < 0 or max_delay < 0 or backoff_factor < 1.0:
        raise ValueError("invalid backoff parameters")
    last_exc: BaseException | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            return fn()
        except exceptions as exc:
            last_exc = exc
            if attempt < max_attempts and base_delay > 0:
                delay = min(max_delay, base_delay * (backoff_factor ** (attempt - 1)))
                time.sleep(delay)
    assert last_exc is not None
    raise last_exc
