from __future__ import annotations

from datavault.joins import anti_join, semi_join


def test_anti_and_semi_join() -> None:
    users = [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}, {"id": 3, "name": "Carol"}]
    banned = [{"id": 2}]

    allowed = list(anti_join(users, banned, on="id"))
    assert [u["id"] for u in allowed] == [1, 3]

    blocked = list(semi_join(users, banned, on="id"))
    assert [u["id"] for u in blocked] == [2]
