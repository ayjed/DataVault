from __future__ import annotations

from datavault.provenance import diff_manifests, format_manifest_diff


def test_format_manifest_diff() -> None:
    diff = diff_manifests(
        "cldr",
        {"version": "48", "sha256": "aaa", "record_count": 100},
        {"version": "49", "sha256": "bbb", "record_count": 105},
    )
    rendered = format_manifest_diff(diff)
    assert "Dataset: cldr" in rendered
    assert "48 -> 49" in rendered
    assert "+5" in rendered
