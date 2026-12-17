"""Tests for reservoir and stratified sampling."""

from __future__ import annotations

from datavault.sampling import reservoir_sample, stratified_sample


def test_reservoir_and_stratified_sample() -> None:
    rows = [{"id": i, "group": "a" if i % 2 == 0 else "b"} for i in range(20)]
    sample = reservoir_sample(rows, 5, seed=42)
    assert len(sample) == 5
    assert sample == reservoir_sample(rows, 5, seed=42)

    strat = stratified_sample(rows, key="group", per_group=2)
    assert len(strat) == 4
    assert sum(1 for r in strat if r["group"] == "a") == 2
    assert sum(1 for r in strat if r["group"] == "b") == 2
