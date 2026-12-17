from __future__ import annotations

from datavault.sampling import head_and_tail


def test_head_and_tail() -> None:
    rows = [{"i": i} for i in range(10)]
    preview = head_and_tail(rows, head=2, tail=3)
    assert [r["i"] for r in preview["head"]] == [0, 1]
    assert [r["i"] for r in preview["tail"]] == [7, 8, 9]
