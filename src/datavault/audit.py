"""Structured audit logging for dataset operations."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass(frozen=True)
class AuditEvent:
    """Single immutable audit log entry."""

    timestamp: str
    actor: str
    action: str
    target: str
    row_count: int


class AuditLog:
    """In-memory structured audit log for dataset operations."""

    def __init__(self) -> None:
        self._events: list[AuditEvent] = []

    def record(
        self,
        *,
        actor: str,
        action: str,
        target: str,
        row_count: int = 0,
    ) -> AuditEvent:
        """Append an audit event with a UTC ISO-8601 timestamp."""
        event = AuditEvent(
            timestamp=datetime.now(timezone.utc).isoformat(),
            actor=actor,
            action=action,
            target=target,
            row_count=row_count,
        )
        self._events.append(event)
        return event

    @property
    def events(self) -> tuple[AuditEvent, ...]:
        """Return all recorded audit events."""
        return tuple(self._events)

    def filter_by(
        self,
        *,
        actor: str | None = None,
        action: str | None = None,
        target: str | None = None,
    ) -> tuple[AuditEvent, ...]:
        """Return audit events matching the supplied non-None filters."""
        return tuple(
            e
            for e in self._events
            if (actor is None or e.actor == actor)
            and (action is None or e.action == action)
            and (target is None or e.target == target)
        )

    def to_ndjson(self, path: str | Path) -> int:
        """Write all recorded audit events as NDJSON and return the event count."""
        out = Path(path)
        with out.open("w", encoding="utf-8", newline="\n") as handle:
            for event in self._events:
                handle.write(json.dumps(asdict(event), separators=(",", ":")) + "\n")
        return len(self._events)
