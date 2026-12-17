from __future__ import annotations

from datavault.aggregate import pivot_counts, rollup_counts


def test_rollup_and_pivot_counts() -> None:
    rows = [
        {"country": "US", "plan": "pro"},
        {"country": "US", "plan": "free"},
        {"country": "US", "plan": "pro"},
        {"country": "GB", "plan": "free"},
    ]
    assert rollup_counts(rows, field="country") == {"US": 3, "GB": 1}
    assert pivot_counts(rows, row_field="country", col_field="plan") == {
        "US": {"pro": 2, "free": 1},
        "GB": {"free": 1},
    }
