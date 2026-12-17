"""Dataset versioning and local snapshot management."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class SnapshotInfo:
    """Metadata for a stored dataset snapshot."""

    version: str
    row_count: int
    sha256: str
    path: Path


class SnapshotStore:
    """File-backed versioned JSONL snapshot store."""

    def __init__(self, root: Path) -> None:
        self._root = Path(root)
        self._root.mkdir(parents=True, exist_ok=True)

    def save(self, version: str, records: Iterable[Mapping[str, Any]]) -> SnapshotInfo:
        """Persist ``records`` as a versioned JSONL snapshot."""
        target = self._root / f"{version}.jsonl"
        digest = hashlib.sha256()
        count = 0
        with target.open("w", encoding="utf-8", newline="\n") as handle:
            for rec in records:
                line = json.dumps(dict(rec), sort_keys=True, separators=(",", ":")) + "\n"
                handle.write(line)
                digest.update(line.encode("utf-8"))
                count += 1
        return SnapshotInfo(
            version=version,
            row_count=count,
            sha256=digest.hexdigest(),
            path=target,
        )

    def load(self, version: str) -> list[dict[str, Any]]:
        """Load all records from snapshot ``version``."""
        target = self._root / f"{version}.jsonl"
        if not target.is_file():
            raise FileNotFoundError(f"snapshot {version!r} not found")
        with target.open("r", encoding="utf-8") as handle:
            return [json.loads(line) for line in handle if line.strip()]

    def list_versions(self) -> list[str]:
        """Return sorted list of stored snapshot version names."""
        return sorted(p.stem for p in self._root.glob("*.jsonl"))

    def verify(self, version: str, expected_sha256: str) -> bool:
        """Verify that stored snapshot ``version`` matches ``expected_sha256``."""
        target = self._root / f"{version}.jsonl"
        if not target.is_file():
            raise FileNotFoundError(f"snapshot {version!r} not found")
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        return digest.casefold() == expected_sha256.casefold()

    def diff_versions(self, v1: str, v2: str, *, key: str) -> Any:
        """Reconcile two stored snapshot versions by ``key``."""
        from datavault.reconcile import reconcile_datasets

        return reconcile_datasets(self.load(v1), self.load(v2), key=key)

    def latest_version(self) -> str | None:
        """Return the latest stored snapshot version name, or ``None`` if empty."""
        versions = self.list_versions()
        return versions[-1] if versions else None

    def delete_version(self, version: str) -> bool:
        """Delete stored snapshot ``version`` if present and return whether it existed."""
        target = self._root / f"{version}.jsonl"
        if not target.is_file():
            return False
        target.unlink()
        return True
