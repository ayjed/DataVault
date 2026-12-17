from __future__ import annotations

from datavault.schema import Field, RowValidationResult, Schema


def test_iter_validate_and_validate_many_preserve_row_metadata() -> None:
    schema = Schema({"id": Field(int), "name": Field(str, min_length=1)})
    rows = [{"id": 1, "name": "Alice"}, {"id": "bad", "name": ""}, {"id": 3, "name": "Bob"}]

    results = schema.validate_many(rows, source="users.ndjson")
    assert len(results) == 3
    assert isinstance(results[0], RowValidationResult)
    assert results[0].is_valid is True
    assert results[0].row_index == 0
    assert results[0].source == "users.ndjson"

    assert results[1].is_valid is False
    assert results[1].row_index == 1
    assert len(results[1].issues) == 2

    first_only = list(schema.iter_validate(rows, first_error=True, source="stream"))
    assert len(first_only[1].issues) == 1
    assert first_only[2].is_valid is True
