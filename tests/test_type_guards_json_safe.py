from __future__ import annotations

import pytest

from datavault.type_guards import assert_json_safe


def test_assert_json_safe() -> None:
    assert_json_safe({"a": [1, True, "x", None, 2.5]})
    with pytest.raises(TypeError):
        assert_json_safe({1: "non-str-key"})
    with pytest.raises(ValueError):
        assert_json_safe({"x": float("nan")})
    with pytest.raises(TypeError):
        assert_json_safe({"x": (1, 2)})
