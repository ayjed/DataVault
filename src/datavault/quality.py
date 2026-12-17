"""Data quality and integrity validation for record streams."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from datavault.schema import Schema


@dataclass(frozen=True)
class QualityIssue:
    """Single data quality or integrity issue."""

    row_index: int
    code: str
    field: str | None
    message: str


@dataclass(frozen=True)
class DatasetQualityReport:
    """Summary of dataset quality and integrity checks."""

    total_rows: int
    valid_rows: int
    duplicate_key_count: int
    null_violations: int
    schema_violations: int
    issues: tuple[QualityIssue, ...]

    @property
    def passed(self) -> bool:
        """Return True when no quality issues were recorded."""
        return not self.issues


def check_dataset_quality(
    records: Iterable[Mapping[str, Any]],
    *,
    schema: Schema | None = None,
    unique_keys: Sequence[str] = (),
    non_null_fields: Sequence[str] = (),
    max_issues: int = 1000,
) -> DatasetQualityReport:
    """Validate record streams for uniqueness, completeness, and schema conformance."""
    seen_keys: set[tuple[Any, ...]] = set()
    issues: list[QualityIssue] = []
    total_rows = 0
    valid_rows = 0
    duplicate_key_count = 0
    null_violations = 0
    schema_violations = 0

    for idx, record in enumerate(records):
        total_rows += 1
        row_ok = True

        if unique_keys:
            key = tuple(record.get(k) for k in unique_keys)
            if key in seen_keys:
                duplicate_key_count += 1
                row_ok = False
                if len(issues) < max_issues:
                    issues.append(
                        QualityIssue(
                            row_index=idx,
                            code="duplicate_key",
                            field=",".join(unique_keys),
                            message=f"duplicate key {key!r}",
                        )
                    )
            else:
                seen_keys.add(key)

        for field_name in non_null_fields:
            if record.get(field_name) is None:
                null_violations += 1
                row_ok = False
                if len(issues) < max_issues:
                    issues.append(
                        QualityIssue(
                            row_index=idx,
                            code="null_value",
                            field=field_name,
                            message=f"field {field_name!r} is null or missing",
                        )
                    )

        if schema is not None:
            errors = schema.validate(record)
            if errors:
                schema_violations += len(errors)
                row_ok = False
                for err in errors:
                    if len(issues) >= max_issues:
                        break
                    issues.append(
                        QualityIssue(
                            row_index=idx,
                            code=err.code,
                            field=err.path,
                            message=err.message,
                        )
                    )

        if row_ok:
            valid_rows += 1

    return DatasetQualityReport(
        total_rows=total_rows,
        valid_rows=valid_rows,
        duplicate_key_count=duplicate_key_count,
        null_violations=null_violations,
        schema_violations=schema_violations,
        issues=tuple(issues),
    )


@dataclass(frozen=True)
class FieldQualityScore:
    """Completeness and uniqueness metrics for a single field."""

    field: str
    total_rows: int
    non_null_rows: int
    distinct_values: int
    completeness: float
    uniqueness: float


def field_quality_scores(
    records: Iterable[Mapping[str, Any]],
    *,
    fields: Sequence[str],
) -> dict[str, FieldQualityScore]:
    """Compute per-field completeness and uniqueness ratios over ``records``."""
    total_rows = 0
    non_null: dict[str, int] = {f: 0 for f in fields}
    distinct: dict[str, set[Any]] = {f: set() for f in fields}

    for rec in records:
        total_rows += 1
        for f in fields:
            val = rec.get(f)
            if val is not None:
                non_null[f] += 1
                try:
                    distinct[f].add(val)
                except TypeError:
                    distinct[f].add(repr(val))

    scores: dict[str, FieldQualityScore] = {}
    for f in fields:
        nn = non_null[f]
        dv = len(distinct[f])
        scores[f] = FieldQualityScore(
            field=f,
            total_rows=total_rows,
            non_null_rows=nn,
            distinct_values=dv,
            completeness=(nn / total_rows) if total_rows else 0.0,
            uniqueness=(dv / nn) if nn else 0.0,
        )
    return scores


def assert_quality(
    records: Iterable[Mapping[str, Any]],
    *,
    schema: Schema | None = None,
    unique_keys: Sequence[str] = (),
    non_null_fields: Sequence[str] = (),
) -> DatasetQualityReport:
    """Validate dataset quality and raise ``ValueError`` if any violations are found."""
    report = check_dataset_quality(
        records,
        schema=schema,
        unique_keys=unique_keys,
        non_null_fields=non_null_fields,
    )
    if not report.passed:
        first = report.issues[0] if report.issues else None
        detail = f": row {first.row_index} [{first.code}] {first.message}" if first else ""
        raise ValueError(f"dataset quality check failed{detail}")
    return report
