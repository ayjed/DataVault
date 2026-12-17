from __future__ import annotations

from pathlib import Path

import pytest

from datavault.sanitize import safe_join, sanitize_filename


def test_sanitize_filename_and_safe_join(tmp_path: Path) -> None:
    assert sanitize_filename("../../etc/passwd") == "_.._etc_passwd"
    assert sanitize_filename("report:2026?.csv") == "report_2026_.csv"
    with pytest.raises(ValueError):
        sanitize_filename("...")

    joined = safe_join(tmp_path, "sub", "file.txt")
    assert joined == (tmp_path / "sub" / "file.txt").resolve()

    with pytest.raises(ValueError):
        safe_join(tmp_path, "..", "outside.txt")
