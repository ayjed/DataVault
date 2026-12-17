"""Typed environment variable configuration loader backed by DataVault Schema."""

from __future__ import annotations

import math
import os
from collections.abc import Mapping
from typing import Any

from datavault.coerce import coerce_record
from datavault.schema import Schema


def load_env_config(
    schema: Schema,
    *,
    prefix: str = "",
    environ: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Load, coerce, and validate environment variables against ``schema``."""
    env = os.environ if environ is None else environ
    raw: dict[str, Any] = {}
    types: dict[str, type[Any]] = {}

    for field_name, field in schema.fields.items():
        env_key = f"{prefix}{field_name}".upper()
        if env_key in env:
            raw[field_name] = env[env_key]
            if isinstance(field.python_type, type):
                types[field_name] = field.python_type

    coerced = coerce_record(raw, types=types)
    errors = schema.validate(coerced)
    if errors:
        raise ValueError(f"invalid environment config: {errors[0].message}")
    return coerced


class SecretStr:
    """String wrapper whose ``repr`` and ``str`` never leak the underlying secret."""

    def __init__(self, value: str) -> None:
        self._value = value

    def get_secret_value(self) -> str:
        """Return the underlying secret string."""
        return self._value

    def __repr__(self) -> str:
        return "SecretStr('***')"

    def __str__(self) -> str:
        return "***"


def require_env(name: str, *, environ: Mapping[str, str] | None = None) -> str:
    """Return non-empty environment variable ``name`` or raise ``ValueError``."""
    env = os.environ if environ is None else environ
    val = env.get(name)
    if val is None or not val.strip():
        raise ValueError(f"missing required environment variable: {name}")
    return val


def get_env_int(
    name: str,
    *,
    default: int | None = None,
    environ: Mapping[str, str] | None = None,
) -> int:
    """Read an integer environment variable with explicit validation."""
    env = os.environ if environ is None else environ
    raw = env.get(name)
    if raw is None:
        if default is not None:
            return default
        raise ValueError(f"missing required integer environment variable: {name}")
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"environment variable {name} must be an integer") from exc


def get_env_bool(
    name: str,
    *,
    default: bool | None = None,
    environ: Mapping[str, str] | None = None,
) -> bool:
    """Read a boolean environment variable (true/1/yes/on vs false/0/no/off)."""
    env = os.environ if environ is None else environ
    raw = env.get(name)
    if raw is None:
        if default is not None:
            return default
        raise ValueError(f"missing required boolean environment variable: {name}")
    lowered = raw.strip().lower()
    if lowered in {"1", "true", "yes", "on"}:
        return True
    if lowered in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"environment variable {name} must be a boolean")


def get_env_float(
    name: str,
    *,
    default: float | None = None,
    environ: Mapping[str, str] | None = None,
) -> float:
    """Read a finite float environment variable with explicit validation."""
    env = os.environ if environ is None else environ
    raw = env.get(name)
    if raw is None:
        if default is not None:
            return default
        raise ValueError(f"missing required float environment variable: {name}")
    try:
        val = float(raw)
    except ValueError as exc:
        raise ValueError(f"environment variable {name} must be a float") from exc
    if not math.isfinite(val):
        raise ValueError(f"environment variable {name} must be finite")
    return val
