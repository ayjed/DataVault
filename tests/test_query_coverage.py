"""Additional edge-case tests for datavault.query."""

from __future__ import annotations

from datavault.query import Predicate, filter_records, project_record, sort_records


def test_query_pipeline_operations() -> None:
    rows = [
        {"id": 3, "name": "Charlie", "dept": "eng"},
        {"id": 1, "name": "Alice", "dept": "eng"},
        {"id": 2, "name": "Bob", "dept": "sales"},
    ]
    eng = list(filter_records(rows, Predicate("/dept", "eq", "eng")))
    ordered = sort_records(eng, "/id")
    projected = [project_record(r, ("/id", "/name")) for r in ordered]
    assert projected == [{"/id": 1, "/name": "Alice"}, {"/id": 3, "/name": "Charlie"}]
