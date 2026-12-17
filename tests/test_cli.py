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


def test_cli_summary_and_reconcile(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    left = tmp_path / "left.jsonl"
    right = tmp_path / "right.jsonl"
    left.write_text('{"id":1,"v":"a"}\n{"id":2,"v":"b"}\n', encoding="utf-8")
    right.write_text('{"id":1,"v":"a"}\n{"id":2,"v":"c"}\n', encoding="utf-8")

    assert main(["summary", str(left)]) == 0
    summary_out = json.loads(capsys.readouterr().out)
    assert summary_out["row_count"] == 2

    assert main(["reconcile", str(left), str(right), "--key", "id"]) == 0
    rec_out = json.loads(capsys.readouterr().out)
    assert rec_out["is_identical"] is False
    assert rec_out["unchanged_count"] == 1
    assert rec_out["changed_count"] == 1
