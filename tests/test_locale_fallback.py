"""Tests for explicit CLDR locale fallback chains."""

from __future__ import annotations

from datavault.locales import locale_fallback_chain


def test_locale_fallback_chain() -> None:
    assert locale_fallback_chain("zh-Hant-TW") == ("zh-Hant-TW", "zh-Hant", "zh", "und")
    assert locale_fallback_chain("en_US") == ("en-US", "en", "und")
    assert locale_fallback_chain("") == ("und",)
