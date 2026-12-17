from __future__ import annotations

import json
from pathlib import Path

from datavault.cli import main


def test_cli_hash_subcommand(tmp_path: Path, capsys: object) -> None:
    f = tmp_path / "sample.txt"
    f.write_text("abc", encoding="utf-8")
    assert main(["hash", str(f)]) == 0
    captured = capsys.readouterr()  # type: ignore[attr-defined]
    payload = json.loads(captured.out)
    assert payload["bytes"] == 3
    assert len(payload["sha256"]) == 64
