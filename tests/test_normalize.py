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


def test_normalize_text_profile_and_nested_tuple_keys() -> None:
    assert (
        normalize_text("  Hello   World  ", strip=True, collapse_whitespace=True) == "Hello World"
    )
    assert normalize_text("CAFÉ", casefold=True) == "café"
    result = normalize_keys({"Rows": ({"Name": 1},)}, casefold=True)
    assert result == {"rows": ({"name": 1},)}


def test_normalize_decimal_error_and_edge_branches() -> None:
    with pytest.raises(TypeError, match="requires int, float, str, or Decimal"):
        normalize_decimal(True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="whitespace"):
        normalize_decimal(" 1.0 ")
    with pytest.raises(ValueError, match="invalid decimal"):
        normalize_decimal("abc")
    with pytest.raises(ValueError, match="rounding requires"):
        normalize_decimal("1.2", rounding="ROUND_HALF_UP")
    with pytest.raises(ValueError, match="non-negative"):
        normalize_decimal("1.2", scale=True)  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="must be an integer"):
        normalize_decimal("1.2", scale=1.5)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="non-negative"):
        normalize_decimal("1.2", scale=-1)
    with pytest.raises(ValueError, match="unsupported rounding"):
        normalize_decimal("1.2", scale=1, rounding="ROUND_BOGUS")
    with pytest.raises(ValueError, match="cannot be represented"):
        normalize_decimal("1e100", scale=100)


def test_normalize_date_and_datetime_error_and_dst_branches() -> None:
    from datetime import tzinfo

    assert normalize_date(date(2024, 5, 6)) == date(2024, 5, 6)
    with pytest.raises(TypeError, match="requires a date"):
        normalize_date(123)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="invalid ISO date"):
        normalize_date("2024-02-30")

    with pytest.raises(ValueError, match="invalid ISO datetime"):
        normalize_datetime("not-a-datetime")
    with pytest.raises(TypeError, match="requires a datetime"):
        normalize_datetime(123)  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="target_timezone"):
        normalize_datetime("2024-01-01T12:00:00Z", target_timezone="UTC")  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="assume_timezone"):
        normalize_datetime("2024-01-01T12:00:00", assume_timezone="UTC")  # type: ignore[arg-type]

    class _NullTZ(tzinfo):
        def utcoffset(self, dt: datetime | None) -> None:
            return None

        def dst(self, dt: datetime | None) -> None:
            return None

        def tzname(self, dt: datetime | None) -> str:
            return "NULL"

    with pytest.raises(ValueError, match="UTC offset"):
        normalize_datetime("2024-01-01T12:00:00", assume_timezone=_NullTZ())

    class _FakeDST(tzinfo):
        """Deterministic DST tzinfo (spring-forward gap & fall-back fold) with no tzdata dep."""

        def _is_dst(self, dt: datetime | None) -> bool:
            if dt is None:
                return False
            naive = dt.replace(tzinfo=None)
            if naive < datetime(2024, 3, 10, 2, 0):
                return False
            if naive < datetime(2024, 3, 10, 3, 0):
                return dt.fold == 0
            if naive < datetime(2024, 11, 3, 1, 0):
                return True
            if naive < datetime(2024, 11, 3, 2, 0):
                return dt.fold == 0
            return False

        def fromutc(self, dt: datetime) -> datetime:
            naive_utc = dt.replace(tzinfo=None)
            in_dst = datetime(2024, 3, 10, 7, 0) <= naive_utc < datetime(2024, 11, 3, 6, 0)
            offset = timedelta(hours=-4 if in_dst else -5)
            local = naive_utc + offset
            in_fold = datetime(2024, 11, 3, 6, 0) <= naive_utc < datetime(2024, 11, 3, 7, 0)
            fold = 1 if in_fold else 0
            return local.replace(tzinfo=self, fold=fold)

        def utcoffset(self, dt: datetime | None) -> timedelta:
            return timedelta(hours=-4 if self._is_dst(dt) else -5)

        def dst(self, dt: datetime | None) -> timedelta:
            return timedelta(hours=1 if self._is_dst(dt) else 0)

        def tzname(self, dt: datetime | None) -> str:
            return "EDT" if self._is_dst(dt) else "EST"

    fake_ny = _FakeDST()
    with pytest.raises(ValueError, match="nonexistent"):
        normalize_datetime("2024-03-10T02:30:00", assume_timezone=fake_ny)
    with pytest.raises(ValueError, match="ambiguous"):
        normalize_datetime("2024-11-03T01:30:00", assume_timezone=fake_ny)
