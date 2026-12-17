from __future__ import annotations

import pytest

from datavault.schema import Field, Schema
from datavault.validators import builtin_validators


def test_builtin_validators_and_registry_management() -> None:
    reg = builtin_validators()
    assert "non_empty_string" in reg.names()
    assert "iso_country_code" in reg.names()
    assert "iso_currency_code" in reg.names()

    schema = Schema(
        {
            "country": Field(str, validators=(reg["iso_country_code"],)),
            "currency": Field(str, validators=(reg["iso_currency_code"],)),
            "pct": Field((int, float), validators=(reg["percentage"],)),
            "amount": Field((int, float), validators=(reg["positive_number"],)),
            "label": Field(str, validators=(reg["non_empty_string"],)),
        }
    )
    assert schema.validate(
        {"country": "US", "currency": "USD", "pct": 50, "amount": 10.5, "label": "ok"}
    ) == ()
    issues = schema.validate(
        {"country": "Q1", "currency": "XXX", "pct": 120, "amount": 0, "label": "   "}
    )
    assert len(issues) == 5

    removed = reg.unregister("percentage")
    assert removed.name == "percentage"
    assert "percentage" not in reg
    with pytest.raises(KeyError):
        reg.unregister("percentage")
