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
from datavault.reconcile import reconcile_datasets
from datavault.summary import summarize_dataset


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

    p_summary = sub.add_parser("summary", help="Summarize a JSONL file")
    p_summary.add_argument("path", type=Path)

    p_reconcile = sub.add_parser("reconcile", help="Reconcile two JSONL files by key")
    p_reconcile.add_argument("left", type=Path)
    p_reconcile.add_argument("right", type=Path)
    p_reconcile.add_argument("--key", required=True)

    args = parser.parse_args(argv)

    if args.command == "infer":
        rows = _load_jsonl(args.path)
        print(json.dumps(to_json_schema(infer_schema(rows)), indent=2))
        return 0
    if args.command == "profile":
        rows = _load_jsonl(args.path)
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
    if args.command == "summary":
        rows = _load_jsonl(args.path)
        print(json.dumps(summarize_dataset(rows), indent=2))
        return 0
    if args.command == "reconcile":
        left = _load_jsonl(args.left)
        right = _load_jsonl(args.right)
        report = reconcile_datasets(left, right, key=args.key)
        print(
            json.dumps(
                {
                    "is_identical": report.is_identical,
                    "unchanged_count": report.unchanged_count,
                    "only_left_count": len(report.only_left),
                    "only_right_count": len(report.only_right),
                    "changed_count": len(report.changed),
                },
                indent=2,
            )
        )
        return 0
    return 1  # pragma: no cover


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
