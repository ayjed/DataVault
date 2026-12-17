"""Tests for CLI validate and mask subcommands."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from datavault.cli import main


def test_cli_validate_and_mask(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    schema_path = tmp_path / "schema.json"
    schema_path.write_text(
        json.dumps(
            {
                "type": "object",
                "properties": {"id": {"type": "integer"}, "email": {"type": "string"}},
                "required": ["id"],
            }
        ),
        encoding="utf-8",
    )
    data_path = tmp_path / "data.jsonl"
    data_path.write_text('{"id":1,"email":"alice@example.com"}\n', encoding="utf-8")

    assert main(["validate", str(data_path), "--schema", str(schema_path)]) == 0
    val_out = json.loads(capsys.readouterr().out)
    assert val_out == {"total": 1, "invalid": 0}

    assert main(["mask", str(data_path), "--rule", "email=partial_email"]) == 0
    masked_line = json.loads(capsys.readouterr().out.strip())
    assert masked_line == {"id": 1, "email": "a***@example.com"}
