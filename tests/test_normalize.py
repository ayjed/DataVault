from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from datavault import (
    NormalizationCollisionError,
    NormalizationLossError,
    normalize_date,
    normalize_datetime,
    normalize_decimal,
    normalize_keys,
    normalize_locale_tag,
    normalize_text,
)


def test_text_normalization_is_explicit_and_composable() -> None:
    assert normalize_text("  Ｃafé  ", form="NFKC", strip=True, casefold=True) == "café"
    assert normalize_text("a\t  b", collapse_whitespace=True) == "a b"
    with pytest.raises(ValueError, match="form"):
        normalize_text("x", form="NFKC_CF")
    with pytest.raises(TypeError):
        normalize_text(7)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("EN-latn-us", "en-Latn-US"),
        ("zh-hant-tw-u-ca-gregory", "zh-Hant-TW-u-ca-gregory"),
        ("de-1901-x-phonebk", "de-1901-x-phonebk"),
        ("x-PRIVATE", "x-private"),
        ("EN-gb-OED", "en-GB-oed"),
    ],
)
def test_locale_tag_normalization_changes_syntax_casing_only(source: str, expected: str) -> None:
    assert normalize_locale_tag(source) == expected


@pytest.mark.parametrize(
    "source",
    ["", "en_US", "e", "en--US", "en-abcde-abcde", "en-u", "en-a-foo-a-bar", "x"],
)
def test_locale_tag_normalization_rejects_malformed_tags(source: str) -> None:
    with pytest.raises(ValueError, match="locale tag"):
        normalize_locale_tag(source)


def test_locale_tag_normalization_does_not_resolve_deprecated_aliases() -> None:
    assert normalize_locale_tag("iw-IL") == "iw-IL"
    assert normalize_locale_tag("iw-IL", resolve_deprecated=True) == "he-IL"
    assert normalize_locale_tag("en-GB-oed", resolve_deprecated=True) == "en-GB-oxendict"
    assert normalize_locale_tag("sh-RS", resolve_deprecated=True) == "sh-RS"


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


def test_decimal_normalization_requires_opt_in_for_binary_float_and_rounding() -> None:
    assert normalize_decimal("123.400") == Decimal("123.400")
    assert normalize_decimal(12, scale=2) == Decimal("12.00")
    with pytest.raises(NormalizationLossError, match="float conversion"):
        normalize_decimal(0.1)
    with pytest.raises(NormalizationLossError, match="would change"):
        normalize_decimal("1.235", scale=2, rounding="ROUND_HALF_UP")
    with pytest.raises(ValueError, match="rounding mode is required"):
        normalize_decimal("1.235", scale=2, allow_lossy=True)
    assert normalize_decimal(
        "1.235", scale=2, rounding="ROUND_HALF_UP", allow_lossy=True
    ) == Decimal("1.24")
    with pytest.raises(ValueError, match="finite"):
        normalize_decimal("NaN")


def test_date_and_datetime_normalization_are_explicit_about_zone_and_loss() -> None:
    assert normalize_date("2024-02-29") == date(2024, 2, 29)
    with pytest.raises(ValueError, match="canonical"):
        normalize_date("20240229")
    with pytest.raises(TypeError, match="lossy"):
        normalize_date(datetime(2024, 1, 1, 12))

    with pytest.raises(ValueError, match="assume_timezone"):
        normalize_datetime(datetime(2024, 1, 1, 12))
    assert normalize_datetime(datetime(2024, 1, 1, 12), assume_timezone=timezone.utc) == datetime(
        2024, 1, 1, 12, tzinfo=timezone.utc
    )
    assert normalize_datetime("2024-01-01T12:00:00+02:00") == datetime(
        2024, 1, 1, 10, tzinfo=timezone.utc
    )
    assert normalize_datetime(
        datetime(2024, 1, 1, 12, tzinfo=timezone(timedelta(hours=-5))),
        target_timezone=timezone(timedelta(hours=2)),
    ) == datetime(2024, 1, 1, 19, tzinfo=timezone(timedelta(hours=2)))
