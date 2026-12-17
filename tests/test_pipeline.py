"""Tests for composable data transformation pipelines."""

from __future__ import annotations

import pytest

from datavault.pipeline import Pipeline
from datavault.schema import Field, Schema


def test_pipeline_composition() -> None:
    schema = Schema({"user_id": Field(int, required=True), "name": Field(str, required=True)})
    rows = [
        {"id": 1, "name": "alice", "active": True},
        {"id": 1, "name": "alice_dup", "active": True},
        {"id": 2, "name": "bob", "active": False},
        {"id": 3, "name": "charlie", "active": True},
    ]
    pipe = (
        Pipeline()
        .filter(lambda r: bool(r.get("active")))
        .deduplicate(keys=("id",))
        .map(lambda r: {**r, "name": str(r["name"]).upper()})
        .select(("id", "name"))
        .rename({"id": "user_id"})
        .validate(schema)
    )
    assert pipe.to_list(rows) == [
        {"user_id": 1, "name": "ALICE"},
        {"user_id": 3, "name": "CHARLIE"},
    ]


def test_pipeline_validation_error() -> None:
    schema = Schema({"id": Field(int, required=True)})
    pipe = Pipeline().validate(schema)
    with pytest.raises(ValueError, match="failed validation"):
        pipe.to_list([{"id": "bad"}])
