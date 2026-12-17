"""Minimal dependency-free CLI for DataVault."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from datavault.infer import infer_schema
from datavault.interchange import (
    iter_csv,
    iter_json,
    iter_ndjson,
    iter_tsv,
    write_csv,
    write_json,
    write_ndjson,
    write_tsv,
)
from datavault.jsonschema import from_json_schema, to_json_schema
from datavault.masking import mask_records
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

    p_validate = sub.add_parser("validate", help="Validate a JSONL file against a JSON Schema")
    p_validate.add_argument("path", type=Path)
    p_validate.add_argument("--schema", type=Path, required=True)

    p_mask = sub.add_parser("mask", help="Mask PII fields in a JSONL file")
    p_mask.add_argument("path", type=Path)
    p_mask.add_argument("--rule", action="append", default=[], help="field=mode")

    p_convert = sub.add_parser("convert", help="Convert between NDJSON and JSON")
    p_convert.add_argument("src", type=Path)
    p_convert.add_argument("dst", type=Path)

    p_hash = sub.add_parser("hash", help="Compute streaming SHA-256 checksum of a file")
    p_hash.add_argument("path", type=Path)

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
    if args.command == "validate":
        rows = _load_jsonl(args.path)
        schema_doc = json.loads(args.schema.read_text(encoding="utf-8"))
        schema = from_json_schema(schema_doc)
        invalid_count = sum(1 for r in rows if schema.validate(r))
        print(json.dumps({"total": len(rows), "invalid": invalid_count}, indent=2))
        return 0 if invalid_count == 0 else 1
    if args.command == "mask":
        rows = _load_jsonl(args.path)
        rules = dict(item.split("=", 1) for item in args.rule if "=" in item)
        for masked in mask_records(rows, rules=rules):
            print(json.dumps(masked, separators=(",", ":")))
        return 0
    if args.command == "convert":
        src_ext = args.src.suffix.lower()
        dst_ext = args.dst.suffix.lower()
        if src_ext == ".csv":
            rows = [dict(r) for r in iter_csv(args.src)]
        elif src_ext == ".tsv":
            rows = [dict(r) for r in iter_tsv(args.src)]
        elif src_ext == ".ndjson":
            rows = [dict(r) for r in iter_ndjson(args.src)]
        else:
            rows = [dict(r) for r in iter_json(args.src)]

        if dst_ext == ".ndjson":
            write_ndjson(rows, args.dst)
        elif dst_ext in {".csv", ".tsv"}:
            cols = list(rows[0].keys()) if rows else []
            if dst_ext == ".csv":
                write_csv(rows, args.dst, columns=cols)
            else:
                write_tsv(rows, args.dst, columns=cols)
        else:
            write_json(rows, args.dst)
        return 0
    if args.command == "hash":
        from datavault.checksum import stream_sha256

        digest = stream_sha256(args.path)
        size = args.path.stat().st_size
        print(json.dumps({"path": str(args.path), "bytes": size, "sha256": digest}, indent=2))
        return 0
    return 1  # pragma: no cover


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
