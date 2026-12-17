"""Incremental processing and watermark-based change detection."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class IncrementalBatch:
    """Result of filtering a record stream by a high-watermark."""

    records: tuple[dict[str, Any], ...]
    next_watermark: Any


def extract_incremental(
    records: Iterable[Mapping[str, Any]],
    *,
    watermark_field: str,
    last_watermark: Any = None,
) -> IncrementalBatch:
    """Return records strictly newer than ``last_watermark`` and the next high-watermark."""
    selected: list[dict[str, Any]] = []
    max_wm = last_watermark

    for rec in records:
        wm = rec.get(watermark_field)
        if wm is None:
            continue
        if last_watermark is None or wm > last_watermark:
            selected.append(dict(rec))
            if max_wm is None or wm > max_wm:
                max_wm = wm

    return IncrementalBatch(records=tuple(selected), next_watermark=max_wm)
