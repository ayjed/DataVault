from __future__ import annotations

from datavault.compatibility import (
    breaking_changes,
    compare_schemas,
    compatibility_to_dict,
    is_backward_compatible,
)
from datavault.schema import Field, Schema


def test_compatibility_helpers_and_dict_report() -> None:
    v1 = Schema({"id": Field(int), "name": Field(str)})
    v2_safe = Schema({"id": Field(int), "name": Field(str), "note": Field(str, required=False)})
    v2_break = Schema({"id": Field(str), "name": Field(str)})

    assert is_backward_compatible(v1, v2_safe) is True
    assert breaking_changes(v1, v2_safe) == ()

    assert is_backward_compatible(v1, v2_break) is False
    brk = breaking_changes(v1, v2_break)
    assert len(brk) == 1
    assert brk[0].path == "/id"

    report = compatibility_to_dict(compare_schemas(v1, v2_break))
    assert report["backward_compatible"] is False
    assert report["breaking_count"] == 1
    assert report["changes"][0]["kind"] == "type_narrowed"
