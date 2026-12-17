"""Tests for typed environment variable configuration loader."""

from __future__ import annotations

import pytest

from datavault.env_config import load_env_config
from datavault.schema import Field, Schema


def test_load_env_config() -> None:
    schema = Schema(
        {
            "port": Field(int, required=True),
            "debug": Field(bool, required=False),
            "host": Field(str, required=True),
        }
    )
    cfg = load_env_config(
        schema,
        prefix="APP_",
        environ={"APP_PORT": "8080", "APP_DEBUG": "true", "APP_HOST": "localhost"},
    )
    assert cfg == {"port": 8080, "debug": True, "host": "localhost"}

    with pytest.raises(ValueError, match="invalid environment config"):
        load_env_config(schema, prefix="APP_", environ={"APP_PORT": "8080"})
