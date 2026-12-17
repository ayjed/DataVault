"""Additional coverage tests for datavault.references."""

from __future__ import annotations

from datavault.references import currency, datasets, language, territory


def test_references_manifest_without_network() -> None:
    all_sets = datasets()
    assert any(d.license == "Unicode-3.0" for d in all_sets)
    assert territory("US")["code"] == "US"
    assert currency("USD")["code"] == "USD"
    assert language("en")["code"] == "en"
