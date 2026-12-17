"""Tests for finite-number and max-depth safety guards."""

from __future__ import annotations

import math

import pytest

from datavault.type_guards import assert_finite_numbers, check_max_depth


def test_type_guards() -> None:
    assert_finite_numbers({"a": [1, 2.5, "ok"]})
    with pytest.raises(ValueError, match="non-finite"):
        assert_finite_numbers({"a": [math.nan]})

    check_max_depth({"a": {"b": [1]}}, max_depth=3)
    with pytest.raises(ValueError, match="max_depth"):
        check_max_depth({"a": {"b": {"c": 1}}}, max_depth=2)
