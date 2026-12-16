"""Opt-in Unicode text and mapping-key normalization with collision checks."""

from __future__ import annotations

import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Literal, overload

from .paths import escape_token

NormalizationForm = Literal["NFC", "NFD", "NFKC", "NFKD"]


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
