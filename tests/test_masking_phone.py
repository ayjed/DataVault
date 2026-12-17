from __future__ import annotations

from datavault.masking import mask_phone


def test_mask_phone() -> None:
    assert mask_phone("+1 (555) 123-4567") == "***-4567"
    assert mask_phone("1234") == "***"
    assert mask_phone(None) is None
