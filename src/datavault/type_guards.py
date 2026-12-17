"""Depth and finite-number safety guards for untrusted nested payloads."""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any


def assert_finite_numbers(value: Any) -> None:
    """Raise ValueError if ``value`` contains NaN or Inf floats."""
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"non-finite float is not allowed: {value!r}")
    if isinstance(value, Mapping):
        for v in value.values():
            assert_finite_numbers(v)
    elif isinstance(value, list):
        for item in value:
            assert_finite_numbers(item)


def check_max_depth(value: Any, *, max_depth: int = 32, _depth: int = 0) -> None:
    """Raise ValueError if nested dict/list depth exceeds ``max_depth``."""
    if _depth > max_depth:
        raise ValueError(f"payload exceeds max_depth={max_depth}")
    if isinstance(value, Mapping):
        for v in value.values():
            check_max_depth(v, max_depth=max_depth, _depth=_depth + 1)
    elif isinstance(value, list):
        for item in value:
            check_max_depth(item, max_depth=max_depth, _depth=_depth + 1)


def assert_json_safe(value: Any, *, max_depth: int = 32) -> None:
    """Validate that ``value`` is bounded-depth, finite, and uses JSON-safe container types."""
    check_max_depth(value, max_depth=max_depth)
    assert_finite_numbers(value)

    def _check_types(node: Any) -> None:
        if node is None or isinstance(node, (bool, int, float, str)):
            return
        if isinstance(node, Mapping):
            for k, v in node.items():
                if not isinstance(k, str):
                    raise TypeError(f"JSON object keys must be str, got {type(k).__name__}")
                _check_types(v)
            return
        if isinstance(node, list):
            for item in node:
                _check_types(item)
            return
        raise TypeError(f"unsupported non-JSON type: {type(node).__name__}")

    _check_types(value)
