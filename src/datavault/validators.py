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

    def __getitem__(self, name: str) -> Validator:
        return self._validators[name]

    def __iter__(self) -> Iterator[str]:
        return iter(self._validators)

    def __len__(self) -> int:
        return len(self._validators)
