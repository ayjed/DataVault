"""Canonical SHA-256 record hashing for content-addressable checks."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Any


def record_hash(
    record: Mapping[str, Any],
    *,
    fields: Sequence[str] | None = None,
) -> str:
    """Compute a deterministic SHA-256 hex digest for ``record`` (or selected ``fields``)."""
    payload = (
        {k: record.get(k) for k in fields}
        if fields is not None
        else dict(record)
    )
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), default=str
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
