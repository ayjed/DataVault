"""Syntax validation and deterministic casing for BCP 47 language tags."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

_ALPHA = re.compile(r"^[A-Za-z]+$")
_ALNUM = re.compile(r"^[A-Za-z0-9]+$")
_DIGITS = re.compile(r"^[0-9]+$")
_GRANDFATHERED = {
    "art-lojban", "cel-gaulish", "en-gb-oed", "i-ami", "i-bnn", "i-default",
    "i-enochian", "i-hak", "i-klingon", "i-lux", "i-mingo", "i-navajo", "i-pwn",
    "i-tao", "i-tay", "i-tsu", "no-bok", "no-nyn", "sgn-be-fr", "sgn-be-nl",
    "sgn-ch-de", "zh-guoyu", "zh-hakka", "zh-min", "zh-min-nan", "zh-xiang",
}


def _normalize_locale_syntax(tag: str) -> str:
    """Validate a BCP 47 tag and apply conventional subtag casing.

    This performs syntax normalization only. It does not resolve deprecated
    subtags, add likely subtags, or infer a region from a language.
    """
    if not isinstance(tag, str):
        raise TypeError("locale tag must be a string")
    subtags = tag.split("-")
    if not subtags or any(not part or len(part) > 8 for part in subtags):
        raise ValueError(f"invalid BCP 47 locale tag: {tag!r}")
    if tag.lower() in _GRANDFATHERED:
        return "-".join(
            part.lower() if index == 0 or part.lower() in {"oed", "nan"}
            else part.upper() if len(part) == 2 and part.isalpha()
            else part.lower()
            for index, part in enumerate(subtags)
        )

    if subtags[0].lower() == "x":
        if len(subtags) < 2 or any(not _ALNUM.fullmatch(part) for part in subtags[1:]):
            raise ValueError(f"invalid BCP 47 locale tag: {tag!r}")
        return "-".join(part.lower() for part in subtags)

    language = subtags[0]
    if not _ALPHA.fullmatch(language) or not (
        2 <= len(language) <= 3 or 4 <= len(language) <= 8
    ):
        raise ValueError(f"invalid BCP 47 locale tag: {tag!r}")
    normalized = [language.lower()]
    index = 1

    if len(language) <= 3:
        extlangs = 0
        while (
            index < len(subtags)
            and len(subtags[index]) == 3
            and _ALPHA.fullmatch(subtags[index])
            and extlangs < 3
        ):
            normalized.append(subtags[index].lower())
            index += 1
            extlangs += 1

    if index < len(subtags) and len(subtags[index]) == 4 and _ALPHA.fullmatch(subtags[index]):
        normalized.append(subtags[index].title())
        index += 1
    if index < len(subtags) and (
        (len(subtags[index]) == 2 and _ALPHA.fullmatch(subtags[index]))
        or (len(subtags[index]) == 3 and _DIGITS.fullmatch(subtags[index]))
    ):
        normalized.append(subtags[index].upper())
        index += 1

    variants: set[str] = set()
    while index < len(subtags):
        part = subtags[index]
        if _ALNUM.fullmatch(part) and (
            5 <= len(part) <= 8 or (len(part) == 4 and part[0].isdigit())
        ):
            folded = part.lower()
            if folded in variants:
                raise ValueError(f"duplicate variant in BCP 47 locale tag: {part!r}")
            variants.add(folded)
            normalized.append(folded)
            index += 1
            continue
        break

    extensions: set[str] = set()
    while index < len(subtags) and len(subtags[index]) == 1 and subtags[index].lower() != "x":
        singleton = subtags[index].lower()
        if not _ALNUM.fullmatch(singleton) or singleton in extensions:
            raise ValueError(f"invalid or duplicate extension in BCP 47 locale tag: {tag!r}")
        extensions.add(singleton)
        normalized.append(singleton)
        index += 1
        start = index
        while (
            index < len(subtags)
            and 2 <= len(subtags[index]) <= 8
            and _ALNUM.fullmatch(subtags[index])
        ):
            normalized.append(subtags[index].lower())
            index += 1
        if index == start:
            raise ValueError(f"extension {singleton!r} has no value in BCP 47 locale tag")

    if index < len(subtags) and subtags[index].lower() == "x":
        normalized.append("x")
        index += 1
        start = index
        while (
            index < len(subtags)
            and 1 <= len(subtags[index]) <= 8
            and _ALNUM.fullmatch(subtags[index])
        ):
            normalized.append(subtags[index].lower())
            index += 1
        if index == start:
            raise ValueError(f"private-use marker has no value in BCP 47 locale tag: {tag!r}")

    if index != len(subtags):
        raise ValueError(f"invalid BCP 47 locale tag: {tag!r}")
    return "-".join(normalized)


def normalize_locale_tag(tag: str, *, resolve_deprecated: bool = False) -> str:
    """Normalize BCP 47 syntax, optionally resolving unambiguous CLDR aliases.

    Alias resolution is opt-in and applies only CLDR aliases marked
    ``deprecated``. Ambiguous aliases raise an error instead of selecting a
    replacement. Other alias reasons, likely-subtag expansion, and locale
    fallback are intentionally left to callers.
    """
    normalized = _normalize_locale_syntax(tag)
    if not resolve_deprecated:
        return normalized

    from .references import cldr_alias

    for _ in range(8):
        alias = cldr_alias("language", normalized)
        full_tag = alias is not None and alias.reason == "deprecated"
        separator = rest = ""
        if not full_tag:
            base, separator, rest = normalized.partition("-")
            alias = cldr_alias("language", base)
        if alias is None or alias.reason != "deprecated":
            return normalized
        if len(alias.replacements) != 1:
            raise ValueError(f"deprecated locale alias {alias.code!r} has multiple replacements")
        replacement = alias.replacements[0].replace("_", "-")
        suffix = separator + rest if separator else ""
        candidate = replacement if full_tag else replacement + suffix
        normalized = _normalize_locale_syntax(candidate)
    raise ValueError("too many deprecated locale aliases while normalizing tag")


def locale_fallback_chain(tag: str) -> tuple[str, ...]:
    """Return an explicit, deterministic BCP-47 fallback chain ending in ``'und'``."""
    parts = [p for p in tag.strip().replace("_", "-").split("-") if p]
    if not parts:
        return ("und",)
    chain: list[str] = []
    for i in range(len(parts), 0, -1):
        candidate = "-".join(parts[:i])
        if candidate not in chain:
            chain.append(candidate)
    if "und" not in chain:
        chain.append("und")
    return tuple(chain)


@dataclass(frozen=True, slots=True)
class LocaleParts:
    """Structured components of a normalized BCP 47 locale tag."""

    language: str
    script: str | None = None
    region: str | None = None
    variants: tuple[str, ...] = ()


def parse_locale_tag(tag: str) -> LocaleParts:
    """Parse and normalize a BCP 47 tag into its primary subtags."""
    normalized = normalize_locale_tag(tag)
    subtags = normalized.split("-")
    language = subtags[0]
    script: str | None = None
    region: str | None = None
    variants: list[str] = []
    idx = 1
    if idx < len(subtags) and len(subtags[idx]) == 4 and subtags[idx].isalpha():
        script = subtags[idx]
        idx += 1
    if idx < len(subtags) and (
        (len(subtags[idx]) == 2 and subtags[idx].isalpha())
        or (len(subtags[idx]) == 3 and subtags[idx].isdigit())
    ):
        region = subtags[idx]
        idx += 1
    while idx < len(subtags):
        part = subtags[idx]
        if len(part) == 1:
            break
        variants.append(part)
        idx += 1
    return LocaleParts(
        language=language,
        script=script,
        region=region,
        variants=tuple(variants),
    )


def match_locale(
    requested: str,
    available: Sequence[str],
    *,
    default: str | None = None,
) -> str | None:
    """Find the best matching locale from ``available`` using deterministic fallback."""
    available_map = {tag.casefold(): tag for tag in available}
    for candidate in locale_fallback_chain(requested):
        if candidate == "und":
            continue
        matched = available_map.get(candidate.casefold())
        if matched is not None:
            return matched
    return default


def is_valid_locale_tag(tag: str) -> bool:
    """Return True if ``tag`` is syntactically valid BCP 47, else False."""
    try:
        normalize_locale_tag(tag)
    except (TypeError, ValueError):
        return False
    return True


def canonicalize_locale_tag(tag: str, *, strict: bool = True) -> str | None:
    """Normalize ``tag`` and resolve unambiguous deprecated CLDR aliases."""
    try:
        return normalize_locale_tag(tag, resolve_deprecated=True)
    except (TypeError, ValueError):
        if strict:
            raise
        return None
