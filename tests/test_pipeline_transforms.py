from __future__ import annotations

from pathlib import Path

from datavault.pipeline import Pipeline


def test_pipeline_fill_na_sort_by_and_to_csv(tmp_path: Path) -> None:
    rows = [
        {"id": 2, "score": None},
        {"id": 1, "score": 10},
    ]
    out_csv = tmp_path / "out.csv"
    count = (
        Pipeline()
        .fill_na({"score": 0})
        .sort_by("id")
        .to_csv(rows, out_csv, columns=("id", "score"))
    )
    assert count == 2
    assert out_csv.read_text(encoding="utf-8") == "id,score\n1,10\n2,0\n"
