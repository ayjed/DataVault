"""Additional edge-case tests for datavault.convert."""

from __future__ import annotations

import dataclasses
import datetime
import decimal
import enum
import uuid
from typing import TypedDict

import pytest

from datavault.convert import to_jsonable as to_json_value


class _Color(enum.Enum):
    RED = "red"


@dataclasses.dataclass
class _Point:
    x: int
    y: int


class _UserTD(TypedDict):
    id: int
    name: str


def test_convert_to_json_value_types() -> None:
    uid = uuid.UUID("12345678-1234-5678-1234-567812345678")
    dt = datetime.datetime(2026, 12, 17, 10, 0, 0, tzinfo=datetime.timezone.utc)
    d = datetime.date(2026, 12, 17)
    dec = decimal.Decimal("12.34")

    assert to_json_value(uid) == str(uid)
    assert to_json_value(dt) == "2026-12-17T10:00:00+00:00"
    assert to_json_value(d) == "2026-12-17"
    assert to_json_value(dec) == "12.34"
    assert to_json_value(_Color.RED) == "red"
    assert to_json_value(_Point(1, 2)) == {"x": 1, "y": 2}
    td: _UserTD = {"id": 1, "name": "Alice"}
    assert to_json_value(td) == {"id": 1, "name": "Alice"}

    with pytest.raises(TypeError):
        to_json_value(object())
