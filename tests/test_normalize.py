from __future__ import annotations

import pytest

from datavault import normalize_keys, normalize_text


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
