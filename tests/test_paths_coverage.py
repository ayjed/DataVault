"""Additional edge-case tests for datavault.paths."""

from __future__ import annotations

import pytest

from datavault.paths import delete_path, get_path, has_path, set_path


def test_paths_get_and_set_nested() -> None:
    doc: dict[str, object] = {"a": {"b": [10, 20]}}
    assert get_path(doc, "/a/b/1") == 20
    assert get_path(doc, "/a/missing", default="fallback") == "fallback"
    assert get_path(doc, "/a/b/99", default="oob") == "oob"
    assert get_path(doc, "/a/b/1/child", default="leaf") == "leaf"

    assert set_path(doc, "", "root") == "root"
    updated = set_path(doc, "/a/c", 99)
    assert get_path(updated, "/a/c") == 99
    assert "c" not in doc["a"]  # type: ignore[operator]

    created = set_path(doc, "/a/b/2/name", "third", create=True)
    assert get_path(created, "/a/b/2/name") == "third"
    appended = set_path(doc, "/a/b/2", 30, create=True)
    assert get_path(appended, "/a/b/2") == 30
    with_dash = set_path(doc, "/a/b/-", 40)
    assert get_path(with_dash, "/a/b/2") == 40


def test_set_path_error_branches() -> None:
    doc: dict[str, object] = {"a": [10, 20]}
    with pytest.raises(ValueError, match="final list segment"):
        set_path(doc, "/a/-/x", 1)
    with pytest.raises(IndexError, match="out of range"):
        set_path(doc, "/a/5", 1)
    with pytest.raises(TypeError, match="cannot set through"):
        set_path(doc, "/a/0/nested", 1)


def test_has_path_and_delete_path_branches() -> None:
    doc: dict[str, object] = {"user": {"name": "Alice", "tags": ["a", "b"], "meta": {"k": "v"}}}
    assert has_path(doc, "/user/name") is True
    assert has_path(doc, "/user/missing") is False

    assert delete_path(doc, "/user/tags/0") == {
        "user": {"name": "Alice", "tags": ["b"], "meta": {"k": "v"}}
    }
    assert doc["user"]["tags"] == ["a", "b"]  # type: ignore[index]
    assert delete_path(doc, "/user/meta/k")["user"]["meta"] == {}

    with pytest.raises(ValueError, match="root"):
        delete_path(doc, "")
    with pytest.raises(KeyError, match="missing path segment"):
        delete_path(doc, "/user/missing")
    with pytest.raises(ValueError, match="invalid list index"):
        delete_path(doc, "/user/tags/01")
    with pytest.raises(IndexError, match="out of range"):
        delete_path(doc, "/user/tags/9")
    with pytest.raises(TypeError, match="cannot delete through"):
        delete_path(doc, "/user/name/sub")
