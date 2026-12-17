from __future__ import annotations

from datavault.contracts import DataContract
from datavault.schema import Field, Schema


def test_contract_to_dict() -> None:
    contract = DataContract(
        name="users",
        version="1.2",
        schema=Schema({"id": Field(int), "email": Field(str)}),
        min_rows=10,
        unique_keys=("id",),
        non_null_fields=("email",),
    )
    d = contract.to_dict()
    assert d["name"] == "users"
    assert d["version"] == "1.2"
    assert d["fields"] == ["email", "id"]
