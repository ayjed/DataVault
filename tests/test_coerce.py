"""Tests for explicit record coercion."""

from __future__ import annotations

import pytest

from datavault.coerce import coerce_record


def test_coerce_record() -> None:
    row = {"id": "42", "score": "3.5", "active": "true", "note": None}
    coerced = coerce_record(row, types={"id": int, "score": float, "active": bool, "note": str})
    assert coerced == {"id": 42, "score": 3.5, "active": True, "note": None}

    with pytest.raises(ValueError, match="cannot coerce"):
        coerce_record({"active": "maybe"}, types={"active": bool})
