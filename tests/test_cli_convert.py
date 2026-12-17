"""Tests for CLI convert subcommand."""

from __future__ import annotations

import json
from pathlib import Path

from datavault.cli import main


def test_cli_convert_ndjson_to_json_and_back(tmp_path: Path) -> None:
    ndjson_path = tmp_path / "in.ndjson"
    json_path = tmp_path / "out.json"
    back_path = tmp_path / "back.ndjson"
    ndjson_path.write_text('{"id":1}\n{"id":2}\n', encoding="utf-8")

    assert main(["convert", str(ndjson_path), str(json_path)]) == 0
    assert json.loads(json_path.read_text(encoding="utf-8")) == [{"id": 1}, {"id": 2}]

    assert main(["convert", str(json_path), str(back_path)]) == 0
    assert back_path.read_text(encoding="utf-8").splitlines() == ['{"id":1}', '{"id":2}']
