from __future__ import annotations

import pytest

from datavault.url_safety import validate_download_url


def test_validate_download_url_allowlist() -> None:
    url = "https://ourairports.com/data/airports.csv"
    assert validate_download_url(url, allowed_hosts=("ourairports.com",)) == url
    with pytest.raises(ValueError, match="allowed_hosts"):
        validate_download_url(url, allowed_hosts=("example.com",))
