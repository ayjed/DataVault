from __future__ import annotations

import pytest

from datavault import (
    MISSING,
    Predicate,
    SortKey,
    escape_token,
    filter_records,
    get_path,
    group_records,
    paginate,
    project_record,
    set_path,
    sort_records,
    split_pointer,
)


def test_pointer_escaping_and_missing_are_distinct_from_null() -> None:
    record = {"a/b": {"~key": None}, "rows": [{"value": 2}]}
    pointer = "/a~1b/~0key"
    assert split_pointer(pointer) == ("a/b", "~key")
    assert escape_token("a/~") == "a~1~0"
    assert get_path(record, pointer) is None
    assert get_path(record, "/missing") is MISSING
    assert get_path(record, "/rows/0/value") == 2
    assert get_path(record, "/rows/00/value") is MISSING
    with pytest.raises(ValueError):
        split_pointer("a/b")
    with pytest.raises(ValueError):
        split_pointer("/bad~2escape")


def test_filter_projects_and_sorts_without_eval_or_type_coercion() -> None:
    records = [
        {"name": "Ada", "score": 10, "meta": {"team": "A"}},
        {"name": "Grace", "score": 12, "meta": {"team": "B"}},
        {"name": "Lin", "score": None, "meta": {"team": "A"}},
        {"name": "Edsger", "meta": {"team": "A"}},
    ]
    matched = list(
        filter_records(records, Predicate("/meta/team", "eq", "A"), Predicate("/score", "gte", 10))
    )
    assert [row["name"] for row in matched] == ["Ada"]
    assert project_record(records[0], ["/name", "/meta/team", "/missing"]) == {
        "/name": "Ada",
        "/meta/team": "A",
    }
    ordered = sort_records(records, SortKey("/score", descending=True))
    assert [row["name"] for row in ordered] == ["Grace", "Ada", "Lin", "Edsger"]
    assert list(paginate(records, offset=1, limit=2)) == records[1:3]
    with pytest.raises(ValueError):
        list(paginate(records, offset=-1))


def test_query_handles_missing_existence_and_incompatible_comparisons() -> None:
    assert Predicate("/x", "exists", False).matches({})
    assert not Predicate("/x", "exists", True).matches({})
    assert not Predicate("/x", "eq", None).matches({})
    assert Predicate("/x", "eq", None).matches({"x": None})
    with pytest.raises(TypeError, match="cannot compare"):
        Predicate("/x", "gt", 2).matches({"x": "three"})
    with pytest.raises(ValueError, match="unsupported"):
        Predicate("/x", "eval", "x").matches({"x": 1})


def test_set_path_copies_containers_and_supports_creation_and_escaping() -> None:
    source = {"a/b": {"~key": None}, "rows": [{"value": 2}]}
    updated = set_path(source, "/a~1b/~0key", "set")
    updated = set_path(updated, "/rows/0/value", 3)
    updated = set_path(updated, "/new/nested/value", True, create=True)
    assert updated == {
        "a/b": {"~key": "set"},
        "rows": [{"value": 3}],
        "new": {"nested": {"value": True}},
    }
    assert source == {"a/b": {"~key": None}, "rows": [{"value": 2}]}
    assert set_path([1], "/-", 2) == [1, 2]
    with pytest.raises(KeyError, match="missing path"):
        set_path({}, "/missing/value", 1)
    with pytest.raises(ValueError, match="invalid list index"):
        set_path([1], "/00", 2)


def test_group_records_preserves_input_order_and_distinguishes_missing_from_null() -> None:
    rows = [{"kind": "a", "value": 1}, {"kind": None}, {"value": 3}, {"kind": "a"}]
    groups = group_records(rows, "/kind")
    assert groups == {"a": [rows[0], rows[3]], None: [rows[1]], MISSING: [rows[2]]}
    assert group_records(rows, "/kind", "/value")[("a", 1)] == [rows[0]]
    with pytest.raises(TypeError, match="hashable"):
        group_records([{"tags": []}], "/tags")
