"""Structured audit logging for dataset operations."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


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
