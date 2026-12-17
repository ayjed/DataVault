from __future__ import annotations

from datavault.sampling import bernoulli_sample, iter_every_nth


def test_iter_every_nth_and_bernoulli_sample() -> None:
    rows = [{"i": i} for i in range(10)]
    assert [r["i"] for r in iter_every_nth(rows, 3, offset=1)] == [1, 4, 7]

    s1 = list(bernoulli_sample(rows, 0.5, seed=42))
    s2 = list(bernoulli_sample(rows, 0.5, seed=42))
    assert s1 == s2
    assert list(bernoulli_sample(rows, 0.0, seed=1)) == []
