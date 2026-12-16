"""Generate a pinned IANA time-zone identifier and link snapshot.

Input is the extracted ``tzdata2026f.tar.gz`` distribution. The generator
reads only Zone/Link identifiers from tzdb source files; it does not bundle
or interpret transition rules.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

VERSION = "2026f"
SOURCE = "https://data.iana.org/time-zones/releases/tzdata2026f.tar.gz"
LICENSE = "Public domain"
FILES = (
    "africa",
    "antarctica",
    "asia",
    "australasia",
    "backward",
    "etcetera",
    "europe",
    "northamerica",
    "southamerica",
)
EXPECTED = {
    "africa": "f2851d4be4a4925cbdc9d56e10d780bccadb89d6ffb9aed78c3e35f97c200aed",
    "antarctica": "e410ad71c9450828c592d21419301d41ac79ce50159fd0ac2d6c5031cb6bdfe6",
    "asia": "02b69728085f6b0c999da70de2f1f9a2d8952b533a450d53bb41e03eb7d0e92e",
    "australasia": "846ba455578e3e0f9eb850f05be3cc06d02ff51bbe4b726f755be9dc765f16c9",
    "backward": "b8296b9ef1ece72d813878132c0f17e2c52b26af6004eeb9c37d049b64cd9401",
    "etcetera": "7281f095b42c13c4ae36b8bcba884e81dbb38127221fc1d9805c4dbf852487db",
    "europe": "fec11bf6c6bd0619a8777bbdaa2ecd184fde291cb4b97efa87d334c7145ba3c2",
    "northamerica": "da7366f6e0862ed15cb787dd056dca3a255df2ec50d19ff0a9f54eeb1562083a",
    "southamerica": "df4f2ae71a6980a76038f51bfc4cdaaca9af5ba8799df0b5bc73283db68c8cd6",
    "LICENSE": "0613408568889f5739e5ae252b722a2659c02002839ad970a63dc5e9174b27cf",
    "version": "9f9a9e6bfd18cd6a0a4d65764931072577edcbb731981a068ef52bba6615b1de",
}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate(source_dir: Path, output: Path) -> dict[str, Any]:
    paths = {name: source_dir / name for name in (*FILES, "LICENSE", "version")}
    hashes = {name: digest(path) for name, path in paths.items()}
    if hashes != EXPECTED:
        raise ValueError(f"source digest mismatch for pinned tzdb {VERSION}: {hashes}")
    if paths["version"].read_text(encoding="ascii").strip() != VERSION:
        raise ValueError(f"source version is not {VERSION}")

    zones: set[str] = set()
    links: dict[str, str] = {}
    for name in FILES:
        for line_number, line in enumerate(paths[name].read_text(encoding="utf-8").splitlines(), 1):
            fields = line.split("#", 1)[0].split()
            if not fields:
                continue
            if fields[0] == "Zone" and len(fields) >= 2:
                if fields[1] in zones:
                    raise ValueError(f"duplicate zone {fields[1]} in {name}:{line_number}")
                zones.add(fields[1])
            elif fields[0] == "Link" and len(fields) >= 3:
                target, alias = fields[1:3]
                previous = links.get(alias)
                if previous is not None and previous != target:
                    raise ValueError(f"conflicting targets for link {alias}")
                links[alias] = target

    if zones.intersection(links):
        raise ValueError("an identifier is declared as both a zone and a link")

    def resolve(identifier: str, active: set[str] | None = None) -> str:
        if identifier in zones:
            return identifier
        if identifier not in links:
            raise ValueError(f"link target {identifier!r} is not declared")
        seen = active or set()
        if identifier in seen:
            raise ValueError(f"cyclic link involving {identifier!r}")
        return resolve(links[identifier], seen | {identifier})

    records = [{"id": name, "canonical": name} for name in sorted(zones)]
    records.extend({"id": name, "canonical": resolve(name)} for name in sorted(links))
    if len(zones) < 300 or len(links) < 100:
        raise ValueError(f"unexpectedly small tzdb index: {len(zones)} zones, {len(links)} links")

    encoded = json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    payload: dict[str, Any] = {
        "version": VERSION,
        "license": LICENSE,
        "source": SOURCE,
        "source_sha256": hashes,
        "sha256": hashlib.sha256(encoded.encode("utf-8")).hexdigest(),
        "zones": len(zones),
        "links": len(links),
        "records": records,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tzdb-dir", type=Path, required=True, help="Extracted tzdata2026f source directory"
    )
    parser.add_argument(
        "--output", type=Path, default=Path("src/datavault/data/iana-tzdb-2026f.json")
    )
    args = parser.parse_args()
    payload = generate(args.tzdb_dir, args.output)
    print(f"Generated tzdb {VERSION}: {payload['zones']} zones, {payload['links']} links")


if __name__ == "__main__":
    main()
