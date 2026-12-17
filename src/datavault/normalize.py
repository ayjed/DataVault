"""Opt-in Unicode text and mapping-key normalization with collision checks."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone, tzinfo
from decimal import (
    ROUND_05UP,
    ROUND_CEILING,
    ROUND_DOWN,
    ROUND_FLOOR,
    ROUND_HALF_DOWN,
    ROUND_HALF_EVEN,
    ROUND_HALF_UP,
    ROUND_UP,
    Decimal,
    InvalidOperation,
)
from types import MappingProxyType
from typing import Any, Literal, overload

from .paths import escape_token

NormalizationForm = Literal["NFC", "NFD", "NFKC", "NFKD"]
_ROUNDING_MODES = {
    "ROUND_05UP": ROUND_05UP,
    "ROUND_CEILING": ROUND_CEILING,
    "ROUND_DOWN": ROUND_DOWN,
    "ROUND_FLOOR": ROUND_FLOOR,
    "ROUND_HALF_DOWN": ROUND_HALF_DOWN,
    "ROUND_HALF_EVEN": ROUND_HALF_EVEN,
    "ROUND_HALF_UP": ROUND_HALF_UP,
    "ROUND_UP": ROUND_UP,
}


class NormalizationLossError(ValueError):
    """A requested normalization would lose information without opt-in."""


class NormalizationCollisionError(ValueError):
    """Two original keys normalize to the same key without losing either name."""

    def __init__(self, path: str, normalized: str, first: str, second: str) -> None:
        self.path = path
        self.normalized_key = normalized
        self.original_keys = (first, second)
        super().__init__(
            f"key normalization collision at {path or '/'}: {first!r} and {second!r} "
            f"both normalize to {normalized!r}"
        )


@dataclass(frozen=True)
class NormalizationResult:
    """Normalized data and a pointer-to-original-key sidecar."""

    value: dict[Any, Any]
    original_keys: Mapping[str, str]


def normalize_text(
    value: str,
    *,
    form: NormalizationForm = "NFC",
    strip: bool = False,
    collapse_whitespace: bool = False,
    casefold: bool = False,
) -> str:
    """Apply explicit Unicode normalization and optional whitespace/case rules."""
    if not isinstance(value, str):
        raise TypeError("normalize_text requires a string")
    if form not in {"NFC", "NFD", "NFKC", "NFKD"}:
        raise ValueError("form must be NFC, NFD, NFKC, or NFKD")
    result = unicodedata.normalize(form, value)
    if strip:
        result = result.strip()
    if collapse_whitespace:
        result = " ".join(result.split())
    if casefold:
        result = result.casefold()
    return result


def normalize_decimal(
    value: int | float | str | Decimal,
    *,
    scale: int | None = None,
    rounding: str | None = None,
    allow_lossy: bool = False,
) -> Decimal:
    """Convert to finite ``Decimal`` and optionally quantize under explicit policy.

    Binary floats and scale changes are rejected unless ``allow_lossy=True``.
    Rounding modes use the standard ``decimal`` names such as ``ROUND_HALF_UP``.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise TypeError("normalize_decimal requires int, float, str, or Decimal")
    if isinstance(value, float) and not allow_lossy:
        raise NormalizationLossError("float conversion requires allow_lossy=True")
    if isinstance(value, str) and value != value.strip():
        raise ValueError("decimal strings must not contain surrounding whitespace")
    try:
        result = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"invalid decimal value: {value!r}") from exc
    if not result.is_finite():
        raise ValueError("decimal value must be finite")
    if scale is None:
        if rounding is not None:
            raise ValueError("rounding requires an explicit scale")
        return result
    if isinstance(scale, bool):
        raise ValueError("scale must be a non-negative integer")
    if not isinstance(scale, int):
        raise TypeError("scale must be an integer")
    if scale < 0:
        raise ValueError("scale must be a non-negative integer")
    if rounding is not None and rounding not in _ROUNDING_MODES:
        raise ValueError(f"unsupported rounding mode: {rounding!r}")
    rounding_mode = ROUND_HALF_EVEN if rounding is None else _ROUNDING_MODES[rounding]
    try:
        quantized = result.quantize(Decimal(1).scaleb(-scale), rounding=rounding_mode)
    except InvalidOperation as exc:
        raise ValueError("decimal cannot be represented at the requested scale") from exc
    if quantized != result:
        if rounding is None:
            raise ValueError("a rounding mode is required when reducing decimal scale")
        if not allow_lossy:
            raise NormalizationLossError(
                f"scale {scale} would change {result}; pass allow_lossy=True to round"
            )
    return quantized


def normalize_date(value: date | str) -> date:
    """Return a date from a date object or canonical ``YYYY-MM-DD`` string."""
    if isinstance(value, datetime):
        raise TypeError("datetime-to-date conversion is lossy; choose the date explicitly")
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        raise TypeError("normalize_date requires a date or ISO date string")
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("date strings must use canonical YYYY-MM-DD form")
    try:
        result = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"invalid ISO date: {value!r}") from exc
    if result.isoformat() != value:
        raise ValueError("date strings must use canonical YYYY-MM-DD form")
    return result


def normalize_datetime(
    value: datetime | str,
    *,
    assume_timezone: tzinfo | None = None,
    target_timezone: tzinfo = timezone.utc,
) -> datetime:
    """Parse an ISO datetime and convert it to a timezone-aware target.

    Naive values require an explicit timezone. Ambiguous or nonexistent local
    times are rejected; callers can provide an aware datetime with an explicit
    ``fold`` choice when their timezone has a repeated wall-clock interval.
    """
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError(f"invalid ISO datetime: {value!r}") from exc
    if not isinstance(value, datetime):
        raise TypeError("normalize_datetime requires a datetime or ISO datetime string")
    if not isinstance(target_timezone, tzinfo):
        raise TypeError("target_timezone must be a tzinfo instance")
    if value.utcoffset() is None:
        if assume_timezone is None:
            raise ValueError("naive datetimes require assume_timezone")
        if not isinstance(assume_timezone, tzinfo):
            raise TypeError("assume_timezone must be a tzinfo instance")
        if value.replace(tzinfo=assume_timezone).utcoffset() is None:
            raise ValueError("assume_timezone must provide a UTC offset")
        candidates: dict[timedelta | None, datetime] = {}
        for fold in (0, 1):
            candidate = value.replace(tzinfo=assume_timezone, fold=fold)
            round_trip = candidate.astimezone(timezone.utc).astimezone(assume_timezone)
            if round_trip.replace(tzinfo=None) == value:
                candidates[candidate.utcoffset()] = candidate
        if not candidates:
            raise ValueError("naive datetime falls in a nonexistent local time")
        if len(candidates) > 1:
            raise ValueError("naive datetime is ambiguous; provide an aware datetime with fold")
        value = next(iter(candidates.values()))
    return value.astimezone(target_timezone)


@overload
def normalize_keys(
    value: Mapping[Any, Any],
    *,
    form: NormalizationForm = "NFC",
    casefold: bool = False,
    recursive: bool = True,
    retain_originals: Literal[False] = False,
) -> dict[Any, Any]: ...


@overload
def normalize_keys(
    value: Mapping[Any, Any],
    *,
    form: NormalizationForm = "NFC",
    casefold: bool = False,
    recursive: bool = True,
    retain_originals: Literal[True],
) -> NormalizationResult: ...


def normalize_keys(
    value: Mapping[Any, Any],
    *,
    form: NormalizationForm = "NFC",
    casefold: bool = False,
    recursive: bool = True,
    retain_originals: bool = False,
) -> dict[Any, Any] | NormalizationResult:
    """Normalize string keys recursively and reject collisions without data loss.

    With ``retain_originals=True``, return the normalized mapping and a sidecar
    from normalized JSON Pointer paths to the original string key spellings.
    """
    origins: dict[str, str] = {}

    def normalize_mapping(mapping: Mapping[Any, Any], path: str) -> dict[Any, Any]:
        result: dict[Any, Any] = {}
        originals: dict[Any, Any] = {}
        for key, item in mapping.items():
            normalized = (
                normalize_text(key, form=form, casefold=casefold) if isinstance(key, str) else key
            )
            key_path = path + "/" + escape_token(str(normalized))
            if normalized in result:
                raise NormalizationCollisionError(
                    key_path, str(normalized), str(originals[normalized]), str(key)
                )
            originals[normalized] = key
            if retain_originals and isinstance(key, str):
                origins[key_path] = key
            result[normalized] = (
                _normalize_nested(item, key_path, normalize_mapping, form, casefold)
                if recursive
                else item
            )
        return result

    normalized_value = normalize_mapping(value, "")
    if retain_originals:
        return NormalizationResult(normalized_value, MappingProxyType(origins))
    return normalized_value


def _normalize_nested(
    value: Any,
    path: str,
    normalize_mapping: Any,
    form: NormalizationForm,
    casefold: bool,
) -> Any:
    if isinstance(value, Mapping):
        return normalize_mapping(value, path)
    if isinstance(value, list):
        return [
            _normalize_nested(item, f"{path}/{index}", normalize_mapping, form, casefold)
            for index, item in enumerate(value)
        ]
    if isinstance(value, tuple):
        return tuple(
            _normalize_nested(item, f"{path}/{index}", normalize_mapping, form, casefold)
            for index, item in enumerate(value)
        )
    return value


def normalize_record_fields(
    record: Mapping[str, Any],
    *,
    fields: Sequence[str],
    form: NormalizationForm = "NFC",
    strip: bool = True,
    casefold: bool = False,
) -> dict[str, Any]:
    """Return a copy of ``record`` with string values in ``fields`` normalized."""
    out = dict(record)
    for field_name in fields:
        val = out.get(field_name)
        if isinstance(val, str):
            out[field_name] = normalize_text(
                val,
                form=form,
                strip=strip,
                casefold=casefold,
            )
    return out
