from __future__ import annotations

from datavault.pipeline import Pipeline


def test_pipeline_drop_and_enumerate_rows() -> None:
    rows = [{"id": "a", "secret": "x"}, {"id": "b", "secret": "y"}]
    out = Pipeline().drop(["secret"]).enumerate_rows(start=1).to_list(rows)
    assert out == [{"id": "a", "row_index": 1}, {"id": "b", "row_index": 2}]
