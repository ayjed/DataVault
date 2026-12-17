from __future__ import annotations

from datavault.timezones import timezone_groups, timezone_links


def test_timezone_links_and_groups() -> None:
    links = timezone_links("America/New_York")
    assert "US/Eastern" in links

    groups = timezone_groups()
    assert "America" in groups
    assert "America/New_York" in groups["America"]
