from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import UUID

import pytest

from datavault.convert import ConversionError, convert_record
from datavault.schema import Field, Schema


def test_convert_record_against_schema() -> None:
    schema = Schema(
        {
            "id": Field(UUID),
            "created": Field(date),
            "amount": Field(Decimal),
            "note": Field(str, nullable=True),
        }
    )
    raw = {
        "id": "12345678-1234-5678-1234-567812345678",
        "created": "2026-12-17",
        "amount": "19.95",
        "note": None,
    }
    converted = convert_record(raw, schema)
    assert converted["id"] == UUID("12345678-1234-5678-1234-567812345678")
    assert converted["created"] == date(2026, 12, 17)
    assert converted["amount"] == Decimal("19.95")
    assert converted["note"] is None

    with pytest.raises(ConversionError) as exc_info:
        convert_record({"id": "not-a-uuid"}, schema)
    assert "/id" in exc_info.value.path
