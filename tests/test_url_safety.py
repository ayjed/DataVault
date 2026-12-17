"""Tests for URL scheme and SSRF safety validation."""

from __future__ import annotations

import pytest

from datavault.url_safety import validate_http_url


def test_validate_http_url() -> None:
    assert validate_http_url("https://example.org/data.csv") == "https://example.org/data.csv"
    with pytest.raises(ValueError, match="disallowed URL scheme"):
        validate_http_url("file:///etc/passwd")
    with pytest.raises(ValueError, match="disallowed local host"):
        validate_http_url("https://localhost/api")
    with pytest.raises(ValueError, match="disallowed private/loopback IP"):
        validate_http_url("https://192.168.1.1/api")
