"""Deterministic data anonymization and PII masking."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable, Iterator, Mapping
from typing import Any


def mask_value(value: Any, mode: str) -> Any:
    """Mask a single value using ``redact``, ``hash_sha256``, ``partial_email``, or ``last4``."""
    if value is None:
        return None
    text = str(value)
    if mode == "redact":
        return "***"
    if mode == "hash_sha256":
        return hashlib.sha256(text.encode("utf-8")).hexdigest()
    if mode == "partial_email":
        if "@" not in text:
            return "***"
        local, domain = text.split("@", 1)
        prefix = local[0] if local else "*"
        return f"{prefix}***@{domain}"
    if mode == "last4":
        return f"***{text[-4:]}" if len(text) > 4 else "***"
    raise ValueError(f"unsupported masking mode: {mode!r}")


def mask_records(
    records: Iterable[Mapping[str, Any]],
    *,
    rules: Mapping[str, str],
) -> Iterator[dict[str, Any]]:
    """Lazily mask specified fields in ``records`` without mutating inputs."""
    rule_map = dict(rules)
    for rec in records:
        out = dict(rec)
        for field_name, mode in rule_map.items():
            if field_name in out:
                out[field_name] = mask_value(out[field_name], mode)
        yield out
