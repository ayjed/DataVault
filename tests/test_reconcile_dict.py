from __future__ import annotations

from datavault.reconcile import reconcile_datasets, reconcile_to_dict


def test_reconcile_to_dict() -> None:
    left = [{"id": 1, "val": "a"}, {"id": 2, "val": "b"}]
    right = [{"id": 1, "val": "a2"}, {"id": 3, "val": "c"}]
    report = reconcile_datasets(left, right, key="id")
    d = reconcile_to_dict(report)
    assert d["is_identical"] is False
    assert d["only_left_count"] == 1
    assert d["only_right_count"] == 1
    assert d["changed_count"] == 1
    assert d["changed"][0]["changes"][0]["field"] == "val"
