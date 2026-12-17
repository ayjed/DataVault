"""Reusable, named predicates for structured field validation."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class Validator:
    """A reusable predicate with stable issue-code and message metadata."""

    name: str
    check: Callable[[Any], bool]
    message: str

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[a-z][a-z0-9_]*", self.name):
            raise ValueError("validator names must be lowercase snake_case identifiers")
        if not callable(self.check):
            raise TypeError("validator check must be callable")
        if not self.message:
            raise ValueError("validator message must not be empty")


class ValidatorRegistry(Mapping[str, Validator]):
    """Register and reuse named validators without global mutable state."""

    def __init__(self) -> None:
        self._validators: dict[str, Validator] = {}

    def register(self, name: str, check: Callable[[Any], bool], message: str) -> Validator:
        """Register a predicate once and return its immutable definition."""
        if name in self._validators:
            raise ValueError(f"validator already registered: {name}")
        validator = Validator(name, check, message)
        self._validators[name] = validator
        return validator

    def unregister(self, name: str) -> Validator:
        """Remove and return a registered validator by ``name``."""
        if name not in self._validators:
            raise KeyError(f"validator not registered: {name}")
        return self._validators.pop(name)

    def names(self) -> tuple[str, ...]:
        """Return registered validator names in insertion order."""
        return tuple(self._validators)

    def __getitem__(self, name: str) -> Validator:
        return self._validators[name]

    def __iter__(self) -> Iterator[str]:
        return iter(self._validators)

    def __len__(self) -> int:
        return len(self._validators)


def builtin_validators() -> ValidatorRegistry:
    """Return a fresh registry populated with standard reusable field validators."""
    from datavault.references import currency, territory

    registry = ValidatorRegistry()
    registry.register(
        "non_empty_string",
        lambda v: isinstance(v, str) and bool(v.strip()),
        "must be a non-empty string",
    )
    registry.register(
        "positive_number",
        lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0,
        "must be a positive number",
    )
    registry.register(
        "percentage",
        lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 100,
        "must be a percentage between 0 and 100",
    )
    registry.register(
        "iso_country_code",
        lambda v: isinstance(v, str) and len(v) == 2 and territory(v) is not None,
        "must be a valid CLDR territory code",
    )
    registry.register(
        "iso_currency_code",
        lambda v: isinstance(v, str) and len(v) == 3 and currency(v) is not None,
        "must be a valid CLDR currency code",
    )
    return registry
