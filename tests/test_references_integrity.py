from __future__ import annotations

from datavault.references import verify_reference_integrity


def test_verify_reference_integrity() -> None:
    results = verify_reference_integrity()
    assert results["territories"] is True
    assert results["currencies"] is True
    assert results["languages"] is True
    assert results["timezones"] is True
    assert all(results.values())
