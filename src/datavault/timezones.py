"""Offline access to the bundled, versioned IANA time-zone identifier index."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files
from typing import Any, cast


@dataclass(frozen=True)
class TimeZone:
    """An IANA time-zone identifier and its canonical zone name."""

    identifier: str
    canonical: str

    @property
    def is_link(self) -> bool:
        """Whether this identifier is an IANA link to another zone."""
        return self.identifier != self.canonical


@lru_cache(maxsize=1)
def _catalog() -> dict[str, Any]:
    content = files("datavault").joinpath("data/iana-tzdb-2026f.json").read_text(encoding="utf-8")
    return cast(dict[str, Any], json.loads(content))


@lru_cache(maxsize=1)
def _index() -> dict[str, str]:
    return {record["id"]: record["canonical"] for record in _catalog()["records"]}


def timezones() -> tuple[TimeZone, ...]:
    """Return all canonical zones and links in the bundled tzdb release."""
    return tuple(TimeZone(identifier, canonical) for identifier, canonical in _index().items())


def timezone(identifier: str) -> TimeZone | None:
    """Find an exact, case-sensitive IANA identifier or backward-compatible link."""
    canonical = _index().get(identifier)
    return TimeZone(identifier, canonical) if canonical is not None else None
