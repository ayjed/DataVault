from __future__ import annotations

from datavault.locales import LocaleParts, match_locale, parse_locale_tag


def test_parse_locale_tag_and_match_locale() -> None:
    parts = parse_locale_tag("zh-hant-tw")
    assert parts == LocaleParts(language="zh", script="Hant", region="TW", variants=())

    assert match_locale("en-GB", ["en-US", "en", "fr"]) == "en"
    assert match_locale("fr-CA", ["en-US", "fr-CA", "fr"]) == "fr-CA"
    assert match_locale("de-DE", ["en-US", "fr"], default="en-US") == "en-US"
