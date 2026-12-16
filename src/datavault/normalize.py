"""Opt-in Unicode text and mapping-key normalization with collision checks."""

from __future__ import annotations

import unicodedata
from collections.abc import Mapping
from typing import Any, Literal

NormalizationForm = Literal["NFC", "NFD", "NFKC", "NFKD"]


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


def normalize_keys(
    value: Mapping[Any, Any],
    *,
    form: NormalizationForm = "NFC",
    casefold: bool = False,
    recursive: bool = True,
) -> dict[Any, Any]:
    """Normalize string keys in a mapping; raise instead of overwriting collisions."""
    result: dict[Any, Any] = {}
    originals: dict[Any, Any] = {}
    for key, item in value.items():
        normalized = (
            normalize_text(key, form=form, casefold=casefold) if isinstance(key, str) else key
        )
        if normalized in result:
            raise ValueError(f"key normalization collision: {originals[normalized]!r} and {key!r}")
        originals[normalized] = key
        result[normalized] = _normalize_value(item, form, casefold) if recursive else item
    return result


def _normalize_value(value: Any, form: NormalizationForm, casefold: bool) -> Any:
    if isinstance(value, Mapping):
        return normalize_keys(value, form=form, casefold=casefold)
    if isinstance(value, list):
        return [_normalize_value(item, form, casefold) for item in value]
    if isinstance(value, tuple):
        return tuple(_normalize_value(item, form, casefold) for item in value)
    return value
