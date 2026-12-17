from __future__ import annotations

from datavault.infer import infer_schema_with_constraints


def test_infer_schema_with_constraints() -> None:
    rows = [
        {"id": 1, "name": "Al", "meta": {"tag": "a"}},
        {"id": 10, "name": "Alice", "meta": {"tag": "ab"}},
    ]
    schema = infer_schema_with_constraints(rows, name="User")
    assert schema.fields["id"].minimum == 1
    assert schema.fields["id"].maximum == 10
    assert schema.fields["name"].min_length == 2
    assert schema.fields["name"].max_length == 5
    assert schema.fields["meta"].schema is not None
    assert schema.fields["meta"].schema.fields["tag"].min_length == 1
    assert schema.validate(rows[0]) == ()
