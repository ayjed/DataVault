from __future__ import annotations

from datetime import date
from decimal import Decimal

from datavault.convert import is_jsonable


def test_is_jsonable() -> None:
    assert is_jsonable({"d": date(2026, 12, 17), "amt": Decimal("1.5")}) is True
    assert is_jsonable({"bad": object()}) is False
    assert is_jsonable(float("nan")) is False
