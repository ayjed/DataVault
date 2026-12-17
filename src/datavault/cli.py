"""Minimal dependency-free CLI for DataVault."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from datavault.infer import infer_schema
from datavault.jsonschema import to_json_schema
from datavault.profiling import profile_records


def _load_jsonl(path: Path) -> list[dict[str, object]]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def main(argv: Sequence[str] | None = None) -> int:
    """Entrypoint for ``python -m datavault.cli``."""
    parser = argparse.ArgumentParser(prog="datavault", description="DataVault CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_infer = sub.add_parser("infer", help="Infer JSON Schema from a JSONL file")
    p_infer.add_argument("path", type=Path)

    p_profile = sub.add_parser("profile", help="Profile a JSONL file")
    p_profile.add_argument("path", type=Path)

    args = parser.parse_args(argv)
    rows = _load_jsonl(args.path)

    if args.command == "infer":
        schema = infer_schema(rows)
        print(json.dumps(to_json_schema(schema), indent=2))
        return 0
    if args.command == "profile":
        prof = profile_records(rows)
        out = {
            "row_count": prof.row_count,
            "fields": {
                k: {
                    "non_null": f.non_null_count,
                    "nulls": f.null_count,
                    "distinct": f.distinct_count,
                }
                for k, f in prof.fields.items()
            },
        }
        print(json.dumps(out, indent=2))
        return 0
    return 1  # pragma: no cover


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
