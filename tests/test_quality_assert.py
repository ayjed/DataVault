from __future__ import annotations

import pytest

from datavault.quality import assert_quality


def test_assert_quality() -> None:
    ok = [{"id": 1, "name": "a"}, {"id": 2, "name": "b"}]
    report = assert_quality(ok, unique_keys=("id",), non_null_fields=("name",))
    assert report.passed is True

    bad = [{"id": 1, "name": "a"}, {"id": 1, "name": "b"}]
    with pytest.raises(ValueError, match="duplicate_key"):
        assert_quality(bad, unique_keys=("id",))
