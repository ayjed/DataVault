from __future__ import annotations

import pytest

from datavault.env_config import SecretStr, get_env_bool, get_env_int, require_env


def test_env_config_typed_helpers_and_secret_str() -> None:
    secret = SecretStr("super-secret")
    assert str(secret) == "***"
    assert repr(secret) == "SecretStr('***')"
    assert secret.get_secret_value() == "super-secret"

    env = {"APP_PORT": "8080", "APP_DEBUG": "true", "APP_TOKEN": "tok"}
    assert require_env("APP_TOKEN", environ=env) == "tok"
    assert get_env_int("APP_PORT", environ=env) == 8080
    assert get_env_int("MISSING_INT", default=42, environ=env) == 42
    assert get_env_bool("APP_DEBUG", environ=env) is True
    assert get_env_bool("MISSING_BOOL", default=False, environ=env) is False

    with pytest.raises(ValueError):
        require_env("MISSING_TOKEN", environ=env)
    with pytest.raises(ValueError):
        get_env_int("APP_TOKEN", environ=env)
    with pytest.raises(ValueError):
        get_env_bool("APP_TOKEN", environ=env)
