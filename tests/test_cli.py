"""Tests for DataVault CLI."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from datavault.cli import main


def test_cli_infer_and_profile(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    jsonl = tmp_path / "data.jsonl"
    jsonl.write_text('{"id":1,"name":"Alice"}\n{"id":2,"name":"Bob"}\n', encoding="utf-8")

    assert main(["infer", str(jsonl)]) == 0
    inferred = json.loads(capsys.readouterr().out)
    assert inferred["type"] == "object"
    assert "id" in inferred["properties"]

    assert main(["profile", str(jsonl)]) == 0
    profiled = json.loads(capsys.readouterr().out)
    assert profiled["row_count"] == 2
    assert profiled["fields"]["id"]["distinct"] == 2
