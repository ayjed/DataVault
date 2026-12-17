"""Typed environment variable configuration loader backed by DataVault Schema."""

from __future__ import annotations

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
