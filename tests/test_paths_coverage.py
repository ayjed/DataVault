"""Additional edge-case tests for datavault.paths."""

from __future__ import annotations

from datavault.paths import get_path, set_path


def test_paths_get_and_set_nested() -> None:
    doc: dict[str, object] = {"a": {"b": [10, 20]}}
    assert get_path(doc, "/a/b/1") == 20
    assert get_path(doc, "/a/missing", default="fallback") == "fallback"

    updated = set_path(doc, "/a/c", 99)
    assert get_path(updated, "/a/c") == 99
    assert "c" not in doc["a"]  # type: ignore[operator]
