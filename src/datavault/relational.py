"""Relational foreign-key integrity validation."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ForeignKeyViolation:
    """Single referential integrity violation."""

    row_index: int
    fk_value: tuple[Any, ...]
    message: str


def validate_foreign_keys(
    child_records: Iterable[Mapping[str, Any]],
    parent_records: Iterable[Mapping[str, Any]],
    *,
    fk: str | Sequence[str],
    pk: str | Sequence[str],
    allow_null: bool = True,
) -> tuple[ForeignKeyViolation, ...]:
    """Validate that every non-null ``fk`` in ``child_records`` exists in ``parent_records``."""
    fk_cols = (fk,) if isinstance(fk, str) else tuple(fk)
    pk_cols = (pk,) if isinstance(pk, str) else tuple(pk)
    if len(fk_cols) != len(pk_cols):
        raise ValueError("fk and pk must have the same number of columns")

    parent_keys = {tuple(p.get(c) for c in pk_cols) for p in parent_records}
    violations: list[ForeignKeyViolation] = []

    for idx, child in enumerate(child_records):
        val = tuple(child.get(c) for c in fk_cols)
        if allow_null and all(v is None for v in val):
            continue
        if val not in parent_keys:
            violations.append(
                ForeignKeyViolation(
                    row_index=idx,
                    fk_value=val,
                    message=f"foreign key {val!r} not found in parent records",
                )
            )
    return tuple(violations)
