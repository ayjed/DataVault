"""Tests for reservoir and stratified sampling."""

from __future__ import annotations

import pytest

from datavault.sampling import (
    bernoulli_sample,
    head_and_tail,
    iter_every_nth,
    reservoir_sample,
    stratified_sample,
)


def test_reservoir_and_stratified_sample() -> None:
    rows = [{"id": i, "group": "a" if i % 2 == 0 else "b"} for i in range(20)]
    sample = reservoir_sample(rows, 5, seed=42)
    assert len(sample) == 5
    assert sample == reservoir_sample(rows, 5, seed=42)
    assert reservoir_sample(rows, 0) == []

    strat = stratified_sample(rows, key="group", per_group=2)
    assert len(strat) == 4
    assert sum(1 for r in strat if r["group"] == "a") == 2
    assert sum(1 for r in strat if r["group"] == "b") == 2

    assert head_and_tail(rows, head=2, tail=0) == {
        "head": [{"id": 0, "group": "a"}, {"id": 1, "group": "b"}],
        "tail": [],
    }

    with pytest.raises(ValueError, match="non-negative"):
        reservoir_sample(rows, -1)
    with pytest.raises(ValueError, match="non-negative"):
        stratified_sample(rows, key="group", per_group=-1)
    with pytest.raises(ValueError, match="positive"):
        list(iter_every_nth(rows, 0))
    with pytest.raises(ValueError, match="non-negative"):
        list(iter_every_nth(rows, 2, offset=-1))
    with pytest.raises(ValueError, match="between 0.0 and 1.0"):
        list(bernoulli_sample(rows, 1.5))
    with pytest.raises(ValueError, match="between 0.0 and 1.0"):
        list(bernoulli_sample(rows, float("nan")))
    with pytest.raises(ValueError, match="non-negative"):
        head_and_tail(rows, head=-1)
