from __future__ import annotations

import pytest

from datavault.contracts import DataContract
from datavault.schema import Field, Schema


def test_data_contract_validate_batch_sla() -> None:
    schema = Schema({"id": Field(int), "score": Field(int, minimum=0)})
    contract = DataContract(name="scores", version="1.0", schema=schema, min_rows=3)

    ok = contract.validate_batch(
        [
            {"id": 1, "score": 10},
            {"id": 2, "score": -1},
            {"id": 3, "score": 5},
            {"id": 4, "score": 8},
        ],
        max_error_rate=0.25,
    )
    assert ok.passed is True
    assert ok.total_rows == 4
    assert ok.invalid_rows == 1
    assert ok.error_rate == pytest.approx(0.25)

    fail_rate = contract.validate_batch(
        [{"id": 1, "score": 10}, {"id": 2, "score": -1}, {"id": 3, "score": -2}],
        max_error_rate=0.2,
    )
    assert fail_rate.passed is False
    assert len(fail_rate.sample_violations) == 2

    fail_min = contract.validate_batch([{"id": 1, "score": 10}], max_error_rate=1.0)
    assert fail_min.passed is False

    with pytest.raises(ValueError):
        contract.validate_batch([], max_error_rate=1.5)
