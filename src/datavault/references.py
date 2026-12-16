"""Offline access to the bundled, versioned CLDR reference snapshot."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files
from typing import Any, cast


@dataclass(frozen=True)
class DatasetInfo:
    """Provenance and size metadata for a bundled reference table."""

    name: str
    version: str
    license: str
    source: str
    records: int
    sha256: str


@lru_cache(maxsize=1)
def _catalog() -> dict[str, Any]:
    content = files("datavault").joinpath("data/cldr-49.json").read_text(encoding="utf-8")
    return cast(dict[str, Any], json.loads(content))


@lru_cache(maxsize=1)
def _indexes() -> dict[str, dict[str, dict[str, str]]]:
    """Build immutable-by-convention lookup tables once for the small snapshot."""
    return {
        dataset: {record["code"].casefold(): record for record in records}
        for dataset, records in _catalog()["datasets"].items()
    }


def datasets() -> tuple[DatasetInfo, ...]:
    """Return metadata for all included datasets without making network calls."""
    catalog = _catalog()
    cldr = tuple(
        DatasetInfo(
            name,
            catalog["version"],
            catalog["license"],
            catalog["source"],
            len(records),
            catalog["sha256"][name],
        )
        for name, records in catalog["datasets"].items()
    )
    from .timezones import _catalog as timezone_catalog

    tzdb = timezone_catalog()
    return cldr + (
        DatasetInfo(
            "timezones",
            tzdb["version"],
            tzdb["license"],
            tzdb["source"],
            len(tzdb["records"]),
            tzdb["sha256"],
        ),
    )


def _lookup(dataset: str, code: str, *, locale: str = "en") -> dict[str, str] | None:
    """Look up a canonical CLDR code, or a declared alias, case-insensitively."""
    if locale.lower() not in {"en", "en-us", "en-gb"}:
        raise ValueError("this snapshot contains English display names only (locale='en')")
    index = _indexes().get(dataset)
    if index is None:
        raise ValueError(f"unknown reference dataset: {dataset}")
    record = index.get(code.casefold())
    return dict(record) if record is not None else None


def territory(code: str, *, locale: str = "en") -> dict[str, str] | None:
    """Find a CLDR territory code and English display name."""
    return _lookup("territories", code, locale=locale)


def language(code: str, *, locale: str = "en") -> dict[str, str] | None:
    """Find a CLDR language identifier and English display name."""
    return _lookup("languages", code, locale=locale)


def currency(code: str, *, locale: str = "en") -> dict[str, str] | None:
    """Find an active CLDR currency code and English display name."""
    return _lookup("currencies", code, locale=locale)
