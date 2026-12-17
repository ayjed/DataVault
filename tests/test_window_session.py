from __future__ import annotations

from datavault.window import session_window


def test_session_window() -> None:
    rows = [{"ts": 1}, {"ts": 3}, {"ts": 10}, {"ts": 12}]
    sessions = list(session_window(rows, timestamp_field="ts", gap=5))
    assert len(sessions) == 2
    assert [r["ts"] for r in sessions[0]] == [1, 3]
    assert [r["ts"] for r in sessions[1]] == [10, 12]
