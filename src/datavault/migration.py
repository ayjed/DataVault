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

    def versions(self) -> tuple[str, ...]:
        """Return registered source versions in insertion order."""
        return tuple(self._steps)

    def has_path(self, *, from_version: str, to_version: str) -> bool:
        """Return True if a finite acyclic migration path exists between versions."""
        ver = from_version
        visited: set[str] = set()
        while ver != to_version:
            if ver in visited:
                return False
            visited.add(ver)
            step = self._steps.get(ver)
            if step is None:
                return False
            ver = step.to_version
        return True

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


def rename_field(old_name: str, new_name: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    """Return a migration transform that renames ``old_name`` to ``new_name``."""

    def _transform(record: dict[str, Any]) -> dict[str, Any]:
        out = dict(record)
        if old_name in out:
            out[new_name] = out.pop(old_name)
        return out

    return _transform


def drop_field(name: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    """Return a migration transform that removes ``name`` if present."""

    def _transform(record: dict[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in record.items() if k != name}

    return _transform


def add_default(name: str, value: Any) -> Callable[[dict[str, Any]], dict[str, Any]]:
    """Return a migration transform that sets ``name`` to ``value`` if missing."""

    def _transform(record: dict[str, Any]) -> dict[str, Any]:
        out = dict(record)
        out.setdefault(name, value)
        return out

    return _transform


def cast_field(
    name: str,
    caster: Callable[[Any], Any],
) -> Callable[[dict[str, Any]], dict[str, Any]]:
    """Return a migration transform that applies ``caster`` to ``name`` when non-null."""

    def _transform(record: dict[str, Any]) -> dict[str, Any]:
        out = dict(record)
        if name in out and out[name] is not None:
            out[name] = caster(out[name])
        return out

    return _transform
