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
class BatchContractResult:
    """Outcome of validating a record stream against a DataContract error-rate SLA."""

    contract_name: str
    contract_version: str
    passed: bool
    total_rows: int
    invalid_rows: int
    error_rate: float
    max_error_rate: float
    sample_violations: tuple[str, ...]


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

    def validate_batch(
        self,
        records: Iterable[Mapping[str, Any]],
        *,
        max_error_rate: float = 0.0,
        max_samples: int = 10,
    ) -> BatchContractResult:
        """Validate ``records`` against schema and ``min_rows`` with an error-rate SLA."""
        if not 0.0 <= max_error_rate <= 1.0:
            raise ValueError("max_error_rate must be between 0.0 and 1.0")
        if max_samples < 0:
            raise ValueError("max_samples must be non-negative")

        total_rows = 0
        invalid_rows = 0
        samples: list[str] = []
        for idx, record in enumerate(records):
            total_rows += 1
            issues = self.schema.validate(record, first_error=True)
            if issues:
                invalid_rows += 1
                if len(samples) < max_samples:
                    samples.append(f"row {idx} [{issues[0].code}]: {issues[0].message}")

        error_rate = (invalid_rows / total_rows) if total_rows else 0.0
        passed = total_rows >= self.min_rows and error_rate <= max_error_rate
        if total_rows < self.min_rows and len(samples) < max_samples:
            samples.append(f"row_count {total_rows} is below min_rows={self.min_rows}")

        return BatchContractResult(
            contract_name=self.name,
            contract_version=self.version,
            passed=passed,
            total_rows=total_rows,
            invalid_rows=invalid_rows,
            error_rate=error_rate,
            max_error_rate=max_error_rate,
            sample_violations=tuple(samples),
        )

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable summary of this contract's configuration."""
        return {
            "name": self.name,
            "version": self.version,
            "min_rows": self.min_rows,
            "unique_keys": list(self.unique_keys),
            "non_null_fields": list(self.non_null_fields),
            "fields": sorted(self.schema.fields.keys()),
        }
