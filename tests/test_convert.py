from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timezone
from decimal import Decimal
from enum import Enum
from typing import Annotated, Literal, TypedDict

try:
    from typing import NotRequired, Required
except ImportError:  # Python 3.10
    from typing_extensions import NotRequired, Required
from uuid import UUID

import pytest

from datavault import (
    ConversionError,
    Field,
    Schema,
    convert_record,
    from_jsonable,
    to_jsonable,
    write_json,
)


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


def test_to_jsonable_finite_float_and_non_finite_decimal() -> None:
    assert to_jsonable(3.5) == 3.5
    with pytest.raises(ConversionError, match="non-finite decimals"):
        to_jsonable(Decimal("NaN"))
    uid = UUID("00000000-0000-0000-0000-000000000001")

    @dataclass
    class Item:
        id: UUID
        price: Decimal

    assert to_jsonable(Item(id=uid, price=Decimal("19.99"))) == {
        "id": str(uid),
        "price": "19.99",
    }


def test_from_jsonable_scalar_collection_and_annotation_edge_cases() -> None:
    with pytest.raises(ValueError, match="bytes_encoding"):
        from_jsonable("x", str, bytes_encoding="hex")

    assert from_jsonable("ok", Literal["ok", "err"]) == "ok"
    with pytest.raises(ConversionError, match="not one of"):
        from_jsonable("no", Literal["ok", "err"])

    assert from_jsonable(7, Annotated[int, "meta"]) == 7

    with pytest.raises(ConversionError, match="union type"):
        from_jsonable("bad", int | bool)
    with pytest.raises(ConversionError, match="expected null"):
        from_jsonable("not-none", type(None))
    with pytest.raises(ConversionError, match="expected a boolean"):
        from_jsonable(1, bool)
    with pytest.raises(ConversionError, match="finite number"):
        from_jsonable(float("inf"), float)
    assert from_jsonable(2, float) == 2.0
    with pytest.raises(ConversionError, match="expected a string"):
        from_jsonable(123, str)
    with pytest.raises(ConversionError, match="invalid decimal"):
        from_jsonable("not-a-dec", Decimal)
    with pytest.raises(ConversionError, match="finite decimal"):
        from_jsonable("NaN", Decimal)
    with pytest.raises(ConversionError, match="invalid ISO datetime"):
        from_jsonable("not-a-dt", datetime)
    with pytest.raises(ConversionError, match="ISO datetime string"):
        from_jsonable(123, datetime)
    with pytest.raises(ConversionError, match="invalid ISO date"):
        from_jsonable("2024-02-30", date)
    with pytest.raises(ConversionError, match="ISO date string"):
        from_jsonable(123, date)
    with pytest.raises(ConversionError, match="invalid ISO time"):
        from_jsonable("99:00:00", time)
    with pytest.raises(ConversionError, match="ISO time string"):
        from_jsonable(123, time)
    with pytest.raises(ConversionError, match="invalid UUID"):
        from_jsonable("bad-uuid", UUID)
    with pytest.raises(ConversionError, match="UUID string"):
        from_jsonable(123, UUID)
    with pytest.raises(ConversionError, match="bytes_encoding"):
        from_jsonable("YWJj", bytes)
    with pytest.raises(ConversionError, match="unknown Status"):
        from_jsonable("nope", Status)
    with pytest.raises(ConversionError, match="expected an array"):
        from_jsonable("nope", list[int])
    with pytest.raises(ConversionError, match="expected an array for a tuple"):
        from_jsonable("nope", tuple[int, str])
    with pytest.raises(ConversionError, match="tuple length"):
        from_jsonable([1], tuple[int, str])
    assert from_jsonable([1, "a"], tuple[int, str]) == (1, "a")
    with pytest.raises(ConversionError, match="expected an object"):
        from_jsonable([], dict[str, int])
    with pytest.raises(ConversionError, match="mapping key collision"):
        from_jsonable(
            {
                "abcdef12-3456-7890-abcd-ef1234567890": 1,
                "abcdef12-3456-7890-abcd-ef1234567890".upper(): 2,
            },
            dict[UUID, int],
        )
    with pytest.raises(ConversionError, match="no conversion"):
        from_jsonable("x", complex)


def test_from_jsonable_dataclass_and_typeddict_errors() -> None:
    class StrictTD(TypedDict, total=False):
        req: Required[int]
        opt: NotRequired[str]

    assert from_jsonable({"req": 1}, StrictTD) == {"req": 1}
    assert from_jsonable({"req": 1, "opt": "x"}, StrictTD) == {"req": 1, "opt": "x"}
    with pytest.raises(ConversionError, match="expected an object"):
        from_jsonable([], StrictTD)
    with pytest.raises(ConversionError, match="missing required field"):
        from_jsonable({}, StrictTD)

    @dataclass
    class WithDefault:
        req: int
        opt: str = "fallback"

    assert from_jsonable({"req": 5}, WithDefault) == WithDefault(req=5)
    with pytest.raises(ConversionError, match="missing required field"):
        from_jsonable({}, WithDefault)


def test_convert_record_errors_and_union_passthrough() -> None:
    schema = Schema({"id": Field(int), "score": Field((int, float))})
    with pytest.raises(ConversionError, match="expected a mapping"):
        convert_record(["bad"], schema)  # type: ignore[arg-type]
    assert convert_record({"id": 1, "score": 2.5}, schema) == {"id": 1, "score": 2.5}
