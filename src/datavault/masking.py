"""Deterministic data anonymization and PII masking."""

from __future__ import annotations

import hashlib
import hmac
from collections.abc import Iterable, Iterator, Mapping, Sequence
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


def pseudonymize_value(value: Any, *, salt: str | bytes) -> str | None:
    """Deterministically pseudonymize ``value`` using HMAC-SHA256 with ``salt``."""
    if value is None:
        return None
    key = salt.encode("utf-8") if isinstance(salt, str) else salt
    return hmac.new(key, str(value).encode("utf-8"), hashlib.sha256).hexdigest()


_DEFAULT_SECRET_KEYS = frozenset(
    {"password", "passwd", "secret", "token", "api_key", "apikey", "authorization"}
)


def redact_secrets(
    record: Mapping[str, Any],
    *,
    secret_keys: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Return a copy of ``record`` with sensitive fields redacted (case-insensitive)."""
    keys = (
        _DEFAULT_SECRET_KEYS
        if secret_keys is None
        else frozenset(k.lower() for k in secret_keys)
    )
    return {
        k: ("***" if k.lower() in keys and v is not None else v)
        for k, v in record.items()
    }


def mask_phone(value: str | None) -> str | None:
    """Mask all but the last 4 digits of a phone string, returning ``None`` for ``None``."""
    if value is None:
        return None
    digits = [ch for ch in value if ch.isdigit()]
    if len(digits) <= 4:
        return "***"
    return f"***-{''.join(digits[-4:])}"
