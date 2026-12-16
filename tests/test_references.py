from __future__ import annotations

import hashlib
import json
from importlib.resources import files

import pytest

from datavault import currency, datasets, language, territory


def test_bundled_cldr_tables_have_versioned_provenance_and_integrity() -> None:
    metadata = tuple(item for item in datasets() if item.name != "timezones")
    assert {item.name for item in metadata} == {"territories", "languages", "currencies"}
    assert all(item.version == "49" and item.license == "Unicode-3.0" for item in metadata)
    assert all(len(item.sha256) == 64 and item.records > 100 for item in metadata)
    catalog = json.loads(
        files("datavault").joinpath("data/cldr-49.json").read_text(encoding="utf-8")
    )
    for item in metadata:
        encoded = json.dumps(
            catalog["datasets"][item.name],
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
        assert hashlib.sha256(encoded).hexdigest() == item.sha256


def test_global_reference_lookup_is_canonical_and_case_insensitive() -> None:
    assert territory("ng")["name"] == "Nigeria"
    assert language("en")["name"] == "English"
    assert currency("usd")["name"] == "US Dollar"
    assert territory("not-a-territory") is None
    assert territory("Turkey") is None  # display-name variants are not identifier aliases


def test_reference_lookup_returns_a_copy_of_cached_snapshot_rows() -> None:
    result = territory("NG")
    assert result is not None
    result["name"] = "changed by caller"
    assert territory("NG")["name"] == "Nigeria"


def test_reference_lookup_does_not_silently_fallback_locales() -> None:
    with pytest.raises(ValueError, match="English display names"):
        territory("NG", locale="fr")


def test_iana_timezones_resolve_canonical_names_and_links() -> None:
    from datavault import TimeZone, timezone, timezones

    assert timezone("Africa/Lagos") == TimeZone("Africa/Lagos", "Africa/Lagos")
    assert timezone("US/Eastern") == TimeZone("US/Eastern", "America/New_York")
    assert timezone("us/eastern") is None
    assert timezone("Mars/Olympus") is None
    identifiers = timezones()
    assert len(identifiers) == 597
    assert sum(zone.is_link for zone in identifiers) == 253


def test_iana_timezone_snapshot_has_versioned_integrity_and_license() -> None:
    catalog = json.loads(
        files("datavault").joinpath("data/iana-tzdb-2026f.json").read_text(encoding="utf-8")
    )
    encoded = json.dumps(
        catalog["records"], ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()
    info = next(item for item in datasets() if item.name == "timezones")
    assert info.version == "2026f"
    assert info.license == "Public domain"
    assert info.source == "https://data.iana.org/time-zones/releases/tzdata2026f.tar.gz"
    assert info.records == catalog["zones"] + catalog["links"]
    assert info.sha256 == hashlib.sha256(encoded).hexdigest()
    assert len(catalog["source_sha256"]) == 11


def test_reference_snapshots_have_unique_keys_and_resolvable_timezone_links() -> None:
    cldr = json.loads(files("datavault").joinpath("data/cldr-49.json").read_text(encoding="utf-8"))
    assert cldr["license"] == "Unicode-3.0"
    assert cldr["version"] == "49"
    for records in cldr["datasets"].values():
        codes = [record["code"] for record in records]
        assert len(codes) == len(set(codes))
        assert len({code.casefold() for code in codes}) == len(codes)
        assert all(
            record["name"] and isinstance(record["display_aliases"], list) for record in records
        )

    from datavault.timezones import _catalog

    timezone_catalog = _catalog()
    rows = timezone_catalog["records"]
    links = {record["id"]: record["canonical"] for record in rows}
    identifiers = set(links)
    assert len(identifiers) == len(rows)
    assert all(canonical in identifiers for canonical in links.values())
    assert all(links[canonical] == canonical for canonical in links.values())
