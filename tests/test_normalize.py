from __future__ import annotations

import pytest

from datavault import NormalizationCollisionError, normalize_keys, normalize_text


def test_text_normalization_is_explicit_and_composable() -> None:
    assert normalize_text("  Ｃafé  ", form="NFKC", strip=True, casefold=True) == "café"
    assert normalize_text("a\t  b", collapse_whitespace=True) == "a b"
    with pytest.raises(ValueError, match="form"):
        normalize_text("x", form="NFKC_CF")
    with pytest.raises(TypeError):
        normalize_text(7)  # type: ignore[arg-type]


def test_key_normalization_recurses_and_rejects_collisions() -> None:
    source = {"Name": [{"Ｃity": "Lagos"}]}
    result = normalize_keys(source, form="NFKC", casefold=True)
    assert result == {"name": [{"city": "Lagos"}]}
    assert source == {"Name": [{"Ｃity": "Lagos"}]}
    with pytest.raises(ValueError, match="collision"):
        normalize_keys({"Name": 1, "name": 2}, casefold=True)


def test_key_normalization_can_retain_original_names_by_pointer() -> None:
    source = {"Naïve": {"A/B": 1}, "Rows": [{"Ｆoo": "x"}]}
    result = normalize_keys(source, form="NFKC", casefold=True, retain_originals=True)
    assert result.value == {"naïve": {"a/b": 1}, "rows": [{"foo": "x"}]}
    assert result.original_keys == {
        "/naïve": "Naïve",
        "/naïve/a~1b": "A/B",
        "/rows": "Rows",
        "/rows/0/foo": "Ｆoo",
    }
    assert source["Naïve"]["A/B"] == 1
    with pytest.raises(NormalizationCollisionError) as error:
        normalize_keys({"Name": 1, "name": 2}, casefold=True)
    assert error.value.original_keys == ("Name", "name")
    assert error.value.normalized_key == "name"
