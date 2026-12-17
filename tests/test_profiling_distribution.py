from __future__ import annotations

import pytest

from datavault.profiling import value_distribution


def test_value_distribution() -> None:
    rows = [{"k": "a"}, {"k": "a"}, {"k": "b"}, {"k": None}]
    assert value_distribution(rows, field="k") == {"a": 2, "b": 1}
    dist = value_distribution(rows, field="k", normalize=True)
    assert dist["a"] == pytest.approx(2 / 3)
    assert dist["b"] == pytest.approx(1 / 3)
