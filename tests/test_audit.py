"""Tests for structured audit logging."""

from __future__ import annotations

from datavault.audit import AuditLog


def test_audit_log() -> None:
    log = AuditLog()
    ev = log.record(actor="etl", action="ingest", target="users", row_count=42)
    assert ev.actor == "etl"
    assert ev.action == "ingest"
    assert ev.row_count == 42
    assert len(log.events) == 1
