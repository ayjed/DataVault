"""Tests for repository license and bundled dataset notice presence."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_license_and_data_directory_present() -> None:
    assert (ROOT / "LICENSE").is_file()
    assert (ROOT / "src" / "datavault" / "data" / "cldr-49.json").is_file()
