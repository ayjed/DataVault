from __future__ import annotations

import pytest

from datavault.adapters import from_columns, to_columns


def test_to_columns_and_from_columns() -> None:
    rows = [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}]
    cols = to_columns(rows)
    assert cols == {"id": [1, 2], "name": ["Alice", "Bob"]}
    assert from_columns(cols) == rows
    assert to_columns([], columns=("a", "b")) == {"a": [], "b": []}
    assert from_columns({}) == []

    with pytest.raises(ValueError):
        from_columns({"a": [1, 2], "b": [1]})
