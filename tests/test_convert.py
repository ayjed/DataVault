from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from enum import Enum
from uuid import UUID

import pytest

from datavault import ConversionError, to_jsonable, write_json


class Status(Enum):
    READY = "ready"


@dataclass
class Profile:
    name: str
    status: Status
    joined: date
    balance: Decimal


def test_common_python_values_convert_without_lossy_decimal_float_casts() -> None:
    profile = Profile("Ada", Status.READY, date(2024, 1, 2), Decimal("12345678901234567890.125"))
    converted = to_jsonable(
        {
            "profile": profile,
            "created": datetime(2024, 1, 2, tzinfo=timezone.utc),
            "id": UUID("12345678-1234-5678-1234-567812345678"),
            "items": (1, 2),
        }
    )
    assert converted == {
        "profile": {
            "name": "Ada",
            "status": "ready",
            "joined": "2024-01-02",
            "balance": "12345678901234567890.125",
        },
        "created": "2024-01-02T00:00:00+00:00",
        "id": "12345678-1234-5678-1234-567812345678",
        "items": [1, 2],
    }


def test_bytes_require_explicit_base64_and_errors_carry_paths() -> None:
    with pytest.raises(ConversionError, match="/payload"):
        to_jsonable({"payload": b"abc"})
    assert to_jsonable({"payload": b"abc"}, bytes_encoding="base64") == {"payload": "YWJj"}
    with pytest.raises(ConversionError, match="object key"):
        to_jsonable({1: "bad"})


def test_cycles_non_finite_values_and_unknown_objects_are_rejected() -> None:
    cycle: dict[str, object] = {}
    cycle["self"] = cycle
    with pytest.raises(ConversionError, match="cyclic"):
        to_jsonable(cycle)
    with pytest.raises(ConversionError, match="non-finite"):
        to_jsonable(float("inf"))
    with pytest.raises(ConversionError, match="no registered"):
        to_jsonable(object())
    with pytest.raises(ValueError, match="bytes_encoding"):
        to_jsonable("x", bytes_encoding="hex")


def test_json_writer_uses_registered_python_value_conversions() -> None:
    import io
    import json

    stream = io.StringIO()
    write_json([{"amount": Decimal("1.2300"), "status": Status.READY}], stream, atomic=False)
    assert json.loads(stream.getvalue()) == [{"amount": "1.2300", "status": "ready"}]
