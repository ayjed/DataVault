from __future__ import annotations

from datavault.pipeline import Pipeline


def test_pipeline_take_skip_tap() -> None:
    seen: list[int] = []
    rows = [{"id": i} for i in range(10)]
    out = (
        Pipeline()
        .skip(2)
        .take(3)
        .tap(lambda r: seen.append(r["id"]))
        .to_list(rows)
    )
    assert [r["id"] for r in out] == [2, 3, 4]
    assert seen == [2, 3, 4]
