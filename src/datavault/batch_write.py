"""Chunked NDJSON writer for large record streams."""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any


def write_ndjson_chunks(
    records: Iterable[Mapping[str, Any]],
    output_dir: Path,
    *,
    chunk_size: int = 1000,
    prefix: str = "part",
) -> list[Path]:
    """Write ``records`` into numbered NDJSON files of up to ``chunk_size`` rows."""
    if chunk_size < 1:
        raise ValueError("chunk_size must be >= 1")
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    batch: list[str] = []
    part_idx = 0

    for rec in records:
        batch.append(json.dumps(dict(rec), separators=(",", ":"), default=str) + "\n")
        if len(batch) >= chunk_size:
            p = out_dir / f"{prefix}-{part_idx:05d}.ndjson"
            p.write_text("".join(batch), encoding="utf-8")
            paths.append(p)
            batch.clear()
            part_idx += 1

    if batch:
        p = out_dir / f"{prefix}-{part_idx:05d}.ndjson"
        p.write_text("".join(batch), encoding="utf-8")
        paths.append(p)

    return paths
