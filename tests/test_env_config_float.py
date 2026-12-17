from __future__ import annotations

import pytest

from datavault.env_config import get_env_float


def test_get_env_float() -> None:
    env = {"RATE": "0.25", "BAD": "nan", "TXT": "abc"}
    assert get_env_float("RATE", environ=env) == 0.25
    assert get_env_float("MISSING", default=1.5, environ=env) == 1.5
    with pytest.raises(ValueError):
        get_env_float("BAD", environ=env)
    with pytest.raises(ValueError):
        get_env_float("TXT", environ=env)
    with pytest.raises(ValueError):
        get_env_float("MISSING", environ=env)
