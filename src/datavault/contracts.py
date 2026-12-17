"""Data contracts combining schema, completeness, and uniqueness SLAs."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from datavault.quality import check_dataset_quality
from datavault.schema import Schema


@dataclass(frozen=True)
class ContractResult:
    """Outcome of enforcing a DataContract on a dataset."""

    contract_name: str
    contract_version: str
    passed: bool
    row_count: int
    violations: tuple[str, ...]


@dataclass(frozen=True)
class DataContract:
    """Declarative data contract for dataset ingestion and export."""

    name: str
    version: str
    schema: Schema
    min_rows: int = 0
    unique_keys: Sequence[str] = ()
    non_null_fields: Sequence[str] = ()

    def enforce(self, records: Iterable[Mapping[str, Any]]) -> ContractResult:
        """Evaluate the contract against ``records``."""
        report = check_dataset_quality(
            records,
            schema=self.schema,
            unique_keys=self.unique_keys,
            non_null_fields=self.non_null_fields,
        )
        violations: list[str] = []
        if report.total_rows < self.min_rows:
            violations.append(
                f"row_count {report.total_rows} is below min_rows={self.min_rows}"
            )
        for issue in report.issues:
            violations.append(f"row {issue.row_index} [{issue.code}]: {issue.message}")

        return ContractResult(
            contract_name=self.name,
            contract_version=self.version,
            passed=not violations,
            row_count=report.total_rows,
            violations=tuple(violations),
        )
