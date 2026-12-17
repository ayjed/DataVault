"""Tests for declarative schema migration."""

from __future__ import annotations

import pytest

from datavault.migration import SchemaMigrator


def test_schema_migrator_multi_hop() -> None:
    migrator = SchemaMigrator()
    migrator.register(
        "v1",
        "v2",
        lambda r: {k: v for k, v in r.items() if k != "name"} | {"full_name": r["name"]},
    )
    migrator.register("v2", "v3", lambda r: {**r, "role": r.get("role", "user")})

    out = list(
        migrator.migrate_stream([{"id": 1, "name": "Alice"}], from_version="v1", to_version="v3")
    )
    assert out == [{"id": 1, "full_name": "Alice", "role": "user"}]


def test_schema_migrator_missing_path() -> None:
    migrator = SchemaMigrator()
    with pytest.raises(ValueError, match="no migration path"):
        migrator.migrate_record({"id": 1}, from_version="v1", to_version="v2")


def test_migration_step_builders() -> None:
    from datavault.migration import add_default, drop_field, rename_field

    migrator = SchemaMigrator()
    migrator.register("v1", "v2", rename_field("name", "full_name"))
    migrator.register("v2", "v3", add_default("role", "viewer"))
    migrator.register("v3", "v4", drop_field("legacy"))

    out = migrator.migrate_record(
        {"id": 1, "name": "Alice", "legacy": True}, from_version="v1", to_version="v4"
    )
    assert out == {"id": 1, "full_name": "Alice", "role": "viewer"}
