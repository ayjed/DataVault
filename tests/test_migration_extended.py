from __future__ import annotations

from datavault.migration import SchemaMigrator, cast_field


def test_migrator_paths_and_cast_field() -> None:
    migrator = SchemaMigrator()
    migrator.register("1.0", "2.0", cast_field("age", int))
    assert migrator.versions() == ("1.0",)
    assert migrator.has_path(from_version="1.0", to_version="2.0") is True
    assert migrator.has_path(from_version="1.0", to_version="3.0") is False
    assert migrator.migrate_record({"age": "42"}, from_version="1.0", to_version="2.0") == {
        "age": 42
    }
