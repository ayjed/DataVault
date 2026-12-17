from __future__ import annotations

import json
from pathlib import Path

from datavault.cli import main


def test_cli_convert_csv_to_ndjson_and_json(tmp_path: Path) -> None:
    csv_path = tmp_path / "in.csv"
    ndjson_path = tmp_path / "out.ndjson"
    json_path = tmp_path / "out.json"
    tsv_path = tmp_path / "out.tsv"

    csv_path.write_text("id,name\n1,Alice\n2,Bob\n", encoding="utf-8")
    assert main(["convert", str(csv_path), str(ndjson_path)]) == 0
    assert main(["convert", str(ndjson_path), str(json_path)]) == 0
    assert main(["convert", str(json_path), str(tsv_path)]) == 0

    loaded = json.loads(json_path.read_text(encoding="utf-8"))
    assert loaded == [{"id": "1", "name": "Alice"}, {"id": "2", "name": "Bob"}]
    assert "id\tname" in tsv_path.read_text(encoding="utf-8")
