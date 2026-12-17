from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import UUID

import pytest

from datavault.coerce import coerce_stream


def test_coerce_stream_extended_types_and_error_policy() -> None:
    rows = [
        {"id": "12345678-1234-5678-1234-567812345678", "d": "2026-12-17", "amt": "12.50"},
        {"id": "bad-uuid", "d": "2026-12-17", "amt": "1.00"},
    ]
    types = {"id": UUID, "d": date, "amt": Decimal}
    skipped = list(coerce_stream(rows, types=types, on_error="skip"))
    assert len(skipped) == 1
    assert skipped[0]["amt"] == Decimal("12.50")

    with pytest.raises(ValueError):
        list(coerce_stream(rows, types=types, on_error="raise"))
