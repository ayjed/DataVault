"""Tests for dataset comparison and reconciliation."""

from __future__ import annotations

from datavault.reconcile import reconcile_datasets


def test_reconcile_datasets() -> None:
    left = [
        {"id": 1, "name": "Alice", "updated_at": "t1"},
        {"id": 2, "name": "Bob", "updated_at": "t1"},
        {"id": 3, "name": "Charlie", "updated_at": "t1"},
    ]
    right = [
        {"id": 1, "name": "Alice", "updated_at": "t2"},
        {"id": 2, "name": "Bobby", "updated_at": "t2"},
        {"id": 4, "name": "Dana", "updated_at": "t2"},
    ]
    report = reconcile_datasets(left, right, key="id", ignore_fields=("updated_at",))
    assert not report.is_identical
    assert report.unchanged_count == 1
    assert report.only_left == ({"id": 3, "name": "Charlie", "updated_at": "t1"},)
    assert report.only_right == ({"id": 4, "name": "Dana", "updated_at": "t2"},)
    assert len(report.changed) == 1
    assert report.changed[0].key == (2,)
    assert report.changed[0].changes[0].field == "name"


def test_reconcile_to_markdown() -> None:
    from datavault.reconcile import reconcile_to_markdown

    identical = reconcile_datasets([{"id": 1}], [{"id": 1}], key="id")
    assert reconcile_to_markdown(identical) == "Datasets are identical."

    diff = reconcile_datasets([{"id": 1, "v": "a"}], [{"id": 1, "v": "b"}], key="id")
    md = reconcile_to_markdown(diff)
    assert "| Changed | 1 |" in md
