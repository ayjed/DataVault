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


def is_valid_timezone(identifier: str) -> bool:
    """Return True if ``identifier`` is a known IANA zone or link."""
    return identifier in _index()


def canonical_timezone(identifier: str) -> str | None:
    """Resolve an IANA zone or link to its canonical identifier, or ``None``."""
    return _index().get(identifier)


def list_timezones(
    *,
    prefix: str | None = None,
    include_links: bool = True,
) -> tuple[TimeZone, ...]:
    """Return bundled IANA timezones, optionally filtered by prefix or canonical-only."""
    items = timezones()
    if not include_links:
        items = tuple(tz for tz in items if not tz.is_link)
    if prefix is not None:
        items = tuple(tz for tz in items if tz.identifier.startswith(prefix))
    return items


def timezone_links(canonical: str) -> tuple[str, ...]:
    """Return all IANA link identifiers that resolve to ``canonical``."""
    return tuple(
        sorted(
            ident
            for ident, target in _index().items()
            if target == canonical and ident != canonical
        )
    )


def timezone_groups() -> dict[str, tuple[str, ...]]:
    """Group canonical IANA timezones by their top-level region prefix."""
    groups: dict[str, list[str]] = {}
    for ident, target in _index().items():
        if ident != target:
            continue
        region = ident.partition("/")[0] if "/" in ident else "Etc"
        groups.setdefault(region, []).append(ident)
    return {region: tuple(sorted(zones)) for region, zones in sorted(groups.items())}
