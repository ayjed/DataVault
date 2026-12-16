from __future__ import annotations

import hashlib
import json
from importlib.resources import files

import pytest

from datavault import currency, datasets, language, territory


def test_bundled_cldr_tables_have_versioned_provenance_and_integrity() -> None:
    metadata = datasets()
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


def test_reference_lookup_does_not_silently_fallback_locales() -> None:
    with pytest.raises(ValueError, match="English display names"):
        territory("NG", locale="fr")
