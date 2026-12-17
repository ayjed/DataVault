from __future__ import annotations

import pytest

from datavault.relational import index_parent_keys


def test_index_parent_keys() -> None:
    users = [{"id": 1, "org": "a"}, {"id": 2, "org": "b"}]
    keys = index_parent_keys(users, pk=("id", "org"))
    assert (1, "a") in keys
    assert (3, "a") not in keys

    with pytest.raises(ValueError):
        index_parent_keys(users, pk=())
