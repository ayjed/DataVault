from __future__ import annotations

import pytest

from datavault.paths import delete_path, has_path


def test_has_path_and_delete_path() -> None:
    doc = {"user": {"name": "Alice", "tags": ["a", "b"]}}
    assert has_path(doc, "/user/name") is True
    assert has_path(doc, "/user/missing") is False

    updated = delete_path(doc, "/user/tags/0")
    assert updated == {"user": {"name": "Alice", "tags": ["b"]}}
    assert doc["user"]["tags"] == ["a", "b"]

    with pytest.raises(ValueError):
        delete_path(doc, "")
