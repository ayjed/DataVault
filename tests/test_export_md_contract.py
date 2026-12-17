from __future__ import annotations

from datavault.contracts import DataContract
from datavault.export_md import contract_to_markdown
from datavault.schema import Field, Schema


def test_contract_to_markdown() -> None:
    contract = DataContract("users", "1.0", Schema({"id": Field(int)}))
    res = contract.enforce([{"id": 1}])
    md = contract_to_markdown(res)
    assert "Contract `users` v1.0: PASS" in md

    batch_res = contract.validate_batch([{"id": "bad"}], max_error_rate=0.0)
    md_batch = contract_to_markdown(batch_res)
    assert "FAIL" in md_batch
    assert "error rate: 100.00%" in md_batch
