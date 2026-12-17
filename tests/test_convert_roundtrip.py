"""Additional roundtrip tests for datavault.convert."""

from __future__ import annotations

import dataclasses
import decimal
import uuid

from datavault.convert import to_jsonable


@dataclasses.dataclass
class _Item:
    id: uuid.UUID
    price: decimal.Decimal


def test_nested_dataclass_to_jsonable() -> None:
    uid = uuid.UUID("00000000-0000-0000-0000-000000000001")
    item = _Item(id=uid, price=decimal.Decimal("19.99"))
    assert to_jsonable(item) == {"id": str(uid), "price": "19.99"}
