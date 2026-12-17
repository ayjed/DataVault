from __future__ import annotations

from datavault.references import dataset_by_name, search_references


def test_dataset_by_name_and_search() -> None:
    info = dataset_by_name("currencies")
    assert info is not None and info.name == "currencies"
    assert dataset_by_name("nonexistent") is None

    matches = search_references("currencies", "us dollar", limit=5)
    assert len(matches) > 0
    assert any(m["code"] == "USD" for m in matches)
