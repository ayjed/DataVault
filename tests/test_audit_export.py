from __future__ import annotations

import json
from pathlib import Path

from datavault.audit import AuditLog


def test_audit_filter_and_ndjson_export(tmp_path: Path) -> None:
    log = AuditLog()
    log.record(actor="alice", action="ingest", target="users", row_count=10)
    log.record(actor="bob", action="export", target="orders", row_count=5)

    assert len(log.filter_by(actor="alice")) == 1
    assert len(log.filter_by(action="export", target="orders")) == 1

    out = tmp_path / "audit.ndjson"
    assert log.to_ndjson(out) == 2
    lines = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
    assert len(lines) == 2
    assert lines[0]["actor"] == "alice"
