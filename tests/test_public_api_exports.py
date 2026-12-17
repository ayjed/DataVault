from __future__ import annotations

import datavault


def test_all_public_exports_are_resolvable() -> None:
    for name in datavault.__all__:
        assert hasattr(datavault, name), f"missing export: {name}"
