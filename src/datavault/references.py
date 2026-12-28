"""Offline access to the bundled, versioned CLDR reference snapshot."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files
from typing import Any, cast

_ALIAS_KINDS = {
    "language": "languages",
    "territory": "territories",
    "script": "scripts",
    "variant": "variants",
    "zone": "zones",
    "subdivision": "subdivisions",
}


@dataclass(frozen=True)
class DatasetInfo:
    """Provenance and size metadata for a bundled reference table."""

    name: str
    version: str
    license: str
    source: str
    records: int
    sha256: str


@dataclass(frozen=True, slots=True)
class CodeAlias:
    """A CLDR identifier alias with every replacement and source provenance."""

    kind: str
    code: str
    replacements: tuple[str, ...]
    reason: str
    version: str
    license: str
    source: str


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


@lru_cache(maxsize=1)
def _alias_indexes() -> dict[str, dict[str, dict[str, Any]]]:
    catalog = _catalog()
    return {
        kind: {
            _alias_key(kind, record["code"]): record
            for record in records
        }
        for kind, records in catalog["aliases"].items()
    }


def _alias_key(kind: str, code: str) -> str:
    return code if kind == "zones" else code.replace("-", "_").casefold()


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
    alias_datasets = tuple(
        DatasetInfo(
            f"{name}_aliases",
            catalog["version"],
            catalog["license"],
            catalog["source"],
            len(records),
            catalog["alias_sha256"][name],
        )
        for name, records in catalog["aliases"].items()
    )
    from .timezones import _catalog as timezone_catalog

    tzdb = timezone_catalog()
    return cldr + alias_datasets + (
        DatasetInfo(
            "timezones",
            tzdb["version"],
            tzdb["license"],
            tzdb["source"],
            len(tzdb["records"]),
            tzdb["sha256"],
        ),
    )


def cldr_alias(kind: str, code: str) -> CodeAlias | None:
    """Look up an exact CLDR code alias without selecting a replacement.

    A code may have several replacements or only a non-deprecation reason.
    The returned tuple and reason preserve those distinctions; display names
    and free text are never treated as identifier aliases.
    """
    if not isinstance(kind, str) or kind not in _ALIAS_KINDS:
        raise ValueError(f"unknown CLDR alias kind: {kind}")
    if not isinstance(code, str):
        raise TypeError("CLDR alias code must be a string")
    dataset = _ALIAS_KINDS[kind]
    row = _alias_indexes()[dataset].get(_alias_key(dataset, code))
    if row is None:
        return None
    catalog = _catalog()
    return CodeAlias(
        kind,
        row["code"],
        tuple(row["replacements"]),
        row["reason"],
        catalog["version"],
        catalog["license"],
        catalog["source"],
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


def _list_dataset(dataset: str, *, prefix: str | None = None) -> tuple[dict[str, str], ...]:
    records = _catalog()["datasets"][dataset]
    if prefix is None:
        return tuple(dict(r) for r in records)
    folded = prefix.casefold()
    return tuple(dict(r) for r in records if r["code"].casefold().startswith(folded))


def list_territories(*, prefix: str | None = None) -> tuple[dict[str, str], ...]:
    """Return bundled CLDR territory records, optionally filtered by code prefix."""
    return _list_dataset("territories", prefix=prefix)


def list_languages(*, prefix: str | None = None) -> tuple[dict[str, str], ...]:
    """Return bundled CLDR language records, optionally filtered by code prefix."""
    return _list_dataset("languages", prefix=prefix)


def list_currencies(*, prefix: str | None = None) -> tuple[dict[str, str], ...]:
    """Return bundled CLDR currency records, optionally filtered by code prefix."""
    return _list_dataset("currencies", prefix=prefix)


def resolve_cldr_alias(kind: str, code: str) -> str | None:
    """Return the single unambiguous CLDR replacement for ``code``, or ``None``."""
    alias = cldr_alias(kind, code)
    if alias is None or len(alias.replacements) != 1:
        return None
    return alias.replacements[0]


def dataset_by_name(name: str) -> DatasetInfo | None:
    """Return ``DatasetInfo`` for a bundled reference dataset by ``name``, or ``None``."""
    for info in datasets():
        if info.name == name:
            return info
    return None


def search_references(
    dataset: str,
    query: str,
    *,
    limit: int = 20,
) -> tuple[dict[str, str], ...]:
    """Case-insensitive substring search over ``code`` and ``name`` in a CLDR dataset."""
    if limit <= 0:
        raise ValueError("limit must be positive")
    records = _catalog()["datasets"].get(dataset)
    if records is None:
        raise ValueError(f"unknown reference dataset: {dataset}")
    needle = query.casefold()
    matches: list[dict[str, str]] = []
    for rec in records:
        if needle in rec["code"].casefold() or needle in rec.get("name", "").casefold():
            matches.append(dict(rec))
            if len(matches) >= limit:
                break
    return tuple(matches)


def _matches_digest(records: object, digest: object) -> bool:
    if not isinstance(records, list) or not records or not isinstance(digest, str):
        return False
    encoded = json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest() == digest


def verify_reference_integrity() -> dict[str, bool]:
    """Recompute the bundled reference table checksums and verify tzdb counts offline."""
    from .timezones import _catalog as timezone_catalog

    catalog = _catalog()
    results: dict[str, bool] = {}
    for group, digests, names, suffix in (
        ("datasets", "sha256", ("currencies", "languages", "territories"), ""),
        ("aliases", "alias_sha256", sorted(_ALIAS_KINDS.values()), "_aliases"),
    ):
        tables = catalog.get(group)
        checksums = catalog.get(digests)
        for name in names:
            results[name + suffix] = (
                isinstance(tables, dict)
                and isinstance(checksums, dict)
                and _matches_digest(tables.get(name), checksums.get(name))
            )

    tzdb = timezone_catalog()
    records = tzdb.get("records")
    valid = _matches_digest(records, tzdb.get("sha256"))
    if valid and isinstance(records, list):
        zones = sum(row["id"] == row["canonical"] for row in records)
        valid = tzdb.get("zones") == zones and tzdb.get("links") == len(records) - zones
    results["timezones"] = valid
    return results
