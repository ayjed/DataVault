"""Additional edge-case tests for datavault.normalize."""

from __future__ import annotations

from datavault.normalize import normalize_text


def test_normalize_text_profiles() -> None:
    assert (
        normalize_text("  Hello   World  ", strip=True, collapse_whitespace=True) == "Hello World"
    )
    assert normalize_text("CAFÉ", casefold=True) == "café"
