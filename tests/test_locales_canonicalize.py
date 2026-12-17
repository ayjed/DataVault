from __future__ import annotations

import pytest

from datavault.locales import canonicalize_locale_tag, is_valid_locale_tag


def test_locale_validation_and_canonicalization() -> None:
    assert is_valid_locale_tag("en-US") is True
    assert is_valid_locale_tag("not a tag!") is False
    assert canonicalize_locale_tag("iw-IL") == "he-IL"
    assert canonicalize_locale_tag("bad tag!", strict=False) is None
    with pytest.raises(ValueError):
        canonicalize_locale_tag("bad tag!", strict=True)
