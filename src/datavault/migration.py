"""Declarative versioned schema migration and record upcasting."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class MigrationStep:
    """Single version-to-version record migration step."""

    from_version: str
    to_version: str
    transform: Callable[[dict[str, Any]], dict[str, Any]]


class SchemaMigrator:
    """Registry of versioned migration steps supporting multi-hop upcasting."""

    def __init__(self) -> None:
        self._steps: dict[str, MigrationStep] = {}

    def register(
        self,
        from_version: str,
        to_version: str,
        transform: Callable[[dict[str, Any]], dict[str, Any]],
    ) -> None:
        """Register a migration step from ``from_version`` to ``to_version``."""
        if from_version in self._steps:
            raise ValueError(f"migration from {from_version!r} is already registered")
        self._steps[from_version] = MigrationStep(
            from_version=from_version,
            to_version=to_version,
            transform=transform,
        )

    def migrate_record(
        self,
        record: Mapping[str, Any],
        *,
        from_version: str,
        to_version: str,
    ) -> dict[str, Any]:
        """Migrate a single record from ``from_version`` to ``to_version``."""
        current = dict(record)
        ver = from_version
        visited: set[str] = set()
        while ver != to_version:
            if ver in visited:
                raise ValueError(f"cyclic migration detected at version {ver!r}")
            visited.add(ver)
            step = self._steps.get(ver)
            if step is None:
                raise ValueError(
                    f"no migration path from {from_version!r} to {to_version!r} (stuck at {ver!r})"
                )
            current = dict(step.transform(current))
            ver = step.to_version
        return current

    def migrate_stream(
        self,
        records: Iterable[Mapping[str, Any]],
        *,
        from_version: str,
        to_version: str,
    ) -> Iterator[dict[str, Any]]:
        """Lazily migrate a stream of records."""
        for rec in records:
            yield self.migrate_record(rec, from_version=from_version, to_version=to_version)
