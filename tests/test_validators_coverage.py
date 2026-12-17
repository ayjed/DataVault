"""Additional coverage tests for datavault.validators."""

from __future__ import annotations

from datavault.validators import ValidatorRegistry


def test_validator_registry() -> None:
    reg = ValidatorRegistry()
    reg.register("even", lambda v: isinstance(v, int) and v % 2 == 0, "must be even")
    assert "even" in reg
