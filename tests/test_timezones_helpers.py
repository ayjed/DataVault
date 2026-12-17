from __future__ import annotations

from datavault.timezones import canonical_timezone, is_valid_timezone, list_timezones


def test_timezone_helpers() -> None:
    assert is_valid_timezone("America/New_York") is True
    assert is_valid_timezone("Mars/Olympus") is False
    assert canonical_timezone("US/Eastern") == "America/New_York"
    assert canonical_timezone("Mars/Olympus") is None

    america = list_timezones(prefix="America/", include_links=False)
    assert len(america) > 10
    assert all(not tz.is_link and tz.identifier.startswith("America/") for tz in america)
