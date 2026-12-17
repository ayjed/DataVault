from __future__ import annotations

from datavault.lineage import LineageGraph


def test_lineage_export_dict_and_mermaid() -> None:
    graph = LineageGraph()
    graph.record("raw_users", "clean_users", operation="normalize")
    graph.record("clean_users", "user_metrics", operation="aggregate")

    assert len(graph.edges) == 2
    d = graph.to_dict()
    assert d["nodes"] == ["clean_users", "raw_users", "user_metrics"]
    assert len(d["edges"]) == 2  # type: ignore[arg-type]

    mmd = graph.to_mermaid()
    assert "flowchart LR" in mmd
    assert "raw_users -->|normalize| clean_users" in mmd
