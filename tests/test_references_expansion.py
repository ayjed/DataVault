from __future__ import annotations

from datavault.references import (
    list_currencies,
    list_languages,
    list_territories,
    resolve_cldr_alias,
)


def test_list_references_and_resolve_alias() -> None:
    territories = list_territories()
    assert len(territories) > 200
    us_list = list_territories(prefix="US")
    assert any(item["code"] == "US" for item in us_list)

    currencies = list_currencies(prefix="US")
    assert any(item["code"] == "USD" for item in currencies)

    languages = list_languages(prefix="en")
    assert any(item["code"] == "en" for item in languages)

    assert resolve_cldr_alias("territory", "UK") == "GB"
    assert resolve_cldr_alias("territory", "US") is None
