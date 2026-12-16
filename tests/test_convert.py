from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timezone
from decimal import Decimal
from enum import Enum
from typing import TypedDict

try:
    from typing import NotRequired
except ImportError:  # Python 3.10
    from typing_extensions import NotRequired
from uuid import UUID

import pytest

from datavault import ConversionError, from_jsonable, to_jsonable, write_json


class Status(Enum):
    READY = "ready"


@dataclass
class Profile:
    name: str
    status: Status
    joined: date
    balance: Decimal


class Preferences(TypedDict):
    locale: str
    timezone: NotRequired[str]


@dataclass
class Envelope:
    profile: Profile
    preferences: Preferences
    tags: tuple[str, ...]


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


def test_typed_round_trip_preserves_records_and_exact_values() -> None:
    original = Envelope(
        Profile("Ada", Status.READY, date(2024, 1, 2), Decimal("1.2300")),
        {"locale": "en-GB"},
        ("reader", "writer"),
    )
    assert from_jsonable(to_jsonable(original), Envelope) == original


def test_typed_conversion_handles_unions_collections_and_scalar_types() -> None:
    source = {
        "value": None,
        "scores": [1, 2.5],
        "lookup": {"2024-01-02": "2.50"},
        "at": "12:30:00",
    }
    result = from_jsonable(
        source,
        dict[str, object],
    )
    assert result == source
    assert from_jsonable("12:30:00", time).isoformat() == "12:30:00"
    assert from_jsonable(None, str | None) is None
    assert from_jsonable("ready", Status) is Status.READY
    assert from_jsonable("1.2300", Decimal) == Decimal("1.2300")


def test_typed_conversion_rejects_ambiguous_or_malformed_values_with_paths() -> None:
    with pytest.raises(ConversionError, match="/profile/balance"):
        from_jsonable(
            {
                "profile": {
                    "name": "Ada",
                    "status": "ready",
                    "joined": "2024-01-02",
                    "balance": True,
                },
                "preferences": {"locale": "en"},
                "tags": [],
            },
            Envelope,
        )
    with pytest.raises(ConversionError, match="unknown field"):
        from_jsonable({"locale": "en", "other": 1}, Preferences)
    with pytest.raises(ConversionError, match="expected an integer"):
        from_jsonable(True, int)
    with pytest.raises(ConversionError, match="invalid base64"):
        from_jsonable("@@", bytes, bytes_encoding="base64")
    assert from_jsonable("YWJj", bytes, bytes_encoding="base64") == b"abc"
