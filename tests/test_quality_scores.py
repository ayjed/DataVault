from __future__ import annotations

import pytest

from datavault.quality import field_quality_scores


def test_field_quality_scores() -> None:
    rows = [
        {"id": 1, "email": "a@x.com"},
        {"id": 2, "email": "a@x.com"},
        {"id": 3, "email": None},
        {"id": 4, "email": "b@x.com"},
    ]
    scores = field_quality_scores(rows, fields=("id", "email"))
    assert scores["id"].completeness == pytest.approx(1.0)
    assert scores["id"].uniqueness == pytest.approx(1.0)
    assert scores["email"].completeness == pytest.approx(0.75)
    assert scores["email"].uniqueness == pytest.approx(2 / 3)
