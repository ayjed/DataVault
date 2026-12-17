"""Tests for DataContract enforcement."""

from __future__ import annotations

from datavault.contracts import DataContract
from datavault.schema import Field, Schema


def test_data_contract_pass_and_fail() -> None:
    contract = DataContract(
        name="users",
        version="1.0.0",
        schema=Schema({"id": Field(int, required=True), "email": Field(str, required=True)}),
        min_rows=2,
        unique_keys=("id",),
        non_null_fields=("email",),
    )

    ok = contract.enforce(
        [{"id": 1, "email": "a@example.com"}, {"id": 2, "email": "b@example.com"}]
    )
    assert ok.passed
    assert ok.row_count == 2
    assert ok.violations == ()

    bad = contract.enforce([{"id": 1, "email": "a@example.com"}])
    assert not bad.passed
    assert "min_rows=2" in bad.violations[0]
