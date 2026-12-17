from __future__ import annotations

import pytest

from datavault.url_safety import is_safe_http_url, validate_http_url


def test_url_safety_ssrf_and_credentials() -> None:
    assert validate_http_url("https://example.com/data.csv") == "https://example.com/data.csv"
    assert is_safe_http_url("https://example.com/data.csv") is True
    assert is_safe_http_url("https://user:pass@example.com/data") is False
    assert is_safe_http_url("https://metadata.internal/latest") is False
    assert is_safe_http_url("https://0.0.0.0/admin") is False
    with pytest.raises(ValueError):
        validate_http_url("https://169.254.169.254/latest/meta-data/")
