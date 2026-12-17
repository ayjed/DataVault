"""Tests for data lineage graph tracking."""

from __future__ import annotations

from datavault.lineage import LineageGraph


def test_lineage_graph_traversal() -> None:
    graph = LineageGraph()
    graph.record("raw_users", "clean_users", operation="normalize")
    graph.record("clean_users", "user_metrics", operation="aggregate")

    assert graph.upstream("user_metrics") == ["clean_users", "raw_users"]
    assert graph.downstream("raw_users") == ["clean_users", "user_metrics"]
