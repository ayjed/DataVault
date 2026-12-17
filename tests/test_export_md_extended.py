from __future__ import annotations

from datavault.export_md import dataset_to_markdown, profile_to_markdown
from datavault.profiling import profile_records


def test_dataset_and_profile_to_markdown() -> None:
    rows = [{"id": 1, "name": "Alice"}, {"id": 2, "name": None}]
    md = dataset_to_markdown(rows, title="Users", columns=("id", "name"))
    assert md.startswith("## Users\n\n| id | name |")

    prof = profile_records(rows)
    prof_md = profile_to_markdown(prof)
    assert "## Dataset Profile (2 rows)" in prof_md
    assert "| name | 2 | 1 | 1 | 1 |" in prof_md
