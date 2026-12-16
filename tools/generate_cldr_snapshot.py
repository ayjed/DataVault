"""Generate the compact CLDR 49 English reference snapshot.

Inputs are upstream `common/main/en.xml`,
`common/supplemental/supplementalData.xml`, and
`common/supplemental/supplementalMetadata.xml` from the pinned release-49 tag.
The generator validates their pinned SHA-256 digests before processing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

VERSION = "49"
SOURCE = "https://github.com/unicode-org/cldr/tree/release-49/common"
LICENSE = "Unicode-3.0"
EXPECTED = {
    "en.xml": "f8cbf26964d0e349fc96d9e5a56292edcbaab25c8e64177ca4f111773dfb79cf",
    "supplementalData.xml": "745150ec1408d50e1a272b65654a5dd645f3e60f5cc2898b576f725b28538d1a",
    "supplementalMetadata.xml": "b06614fc2c9aab3b9a9f7e8bf9328f4f7a95d89b2d2dbb300d0caff0f885c164",
}
ALIAS_TYPES = {
    "language": "languages",
    "territory": "territories",
    "script": "scripts",
    "variant": "variants",
    "zone": "zones",
    "subdivision": "subdivisions",
}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def entries(parent: ET.Element, *, active: set[str] | None = None) -> list[dict[str, str]]:
    grouped: dict[str, dict[str, Any]] = {}
    for node in parent:
        code = node.get("type")
        display = node if (node.text or "").strip() else node.find("displayName")
        name = (display.text or "").strip() if display is not None else ""
        if not code or not name or (active is not None and code not in active):
            continue
        record = grouped.setdefault(code, {"code": code, "name": name, "display_aliases": []})
        alt = node.get("alt")
        if alt:
            if alt in {"short", "variant"}:
                record["display_aliases"].append(name)
        elif record["name"] != name:
            record["display_aliases"].append(name)
    return [
        {
            "code": item["code"],
            "name": item["name"],
            "display_aliases": sorted(set(item["display_aliases"])),
        }
        for item in sorted(grouped.values(), key=lambda value: value["code"])
    ]


def generate(
    main_xml: Path, supplemental_xml: Path, metadata_xml: Path, output: Path
) -> dict[str, Any]:
    sources = {
        "en.xml": main_xml,
        "supplementalData.xml": supplemental_xml,
        "supplementalMetadata.xml": metadata_xml,
    }
    hashes = {name: digest(path) for name, path in sources.items()}
    if hashes != EXPECTED:
        raise ValueError(f"source digest mismatch for pinned CLDR {VERSION}: {hashes}")
    main = ET.parse(main_xml).getroot()
    supplemental = ET.parse(supplemental_xml).getroot()
    locale = main.find("localeDisplayNames")
    assert locale is not None
    active = {
        node.get("iso4217")
        for node in supplemental.findall("currencyData/region/currency")
        if node.get("iso4217") and not node.get("to") and node.get("tender", "true") != "false"
    }
    datasets = {
        "territories": entries(locale.find("territories")),
        "languages": entries(locale.find("languages")),
        "currencies": entries(main.find("numbers/currencies"), active=active),
    }
    metadata = ET.parse(metadata_xml).getroot()
    aliases_parent = metadata.find("metadata/alias")
    if aliases_parent is None:
        raise ValueError("CLDR supplemental metadata is missing its alias section")
    aliases: dict[str, list[dict[str, Any]]] = {}
    for element, dataset in ALIAS_TYPES.items():
        records: list[dict[str, Any]] = []
        seen: set[str] = set()
        for node in aliases_parent.findall(f"{element}Alias"):
            code = node.get("type")
            replacement = node.get("replacement")
            reason = node.get("reason")
            if not code or not replacement or not reason:
                raise ValueError(f"invalid CLDR {element} alias record")
            if code in seen:
                raise ValueError(f"duplicate CLDR {element} alias: {code}")
            seen.add(code)
            records.append(
                {"code": code, "replacements": replacement.split(), "reason": reason}
            )
        aliases[dataset] = sorted(records, key=lambda record: record["code"])
    if (
        len(datasets["territories"]) < 240
        or len(datasets["languages"]) < 600
        or len(datasets["currencies"]) < 150
    ):
        raise ValueError("CLDR source counts fell below safety thresholds")
    payload: dict[str, Any] = {
        "version": VERSION,
        "license": LICENSE,
        "source": SOURCE,
        "source_sha256": hashes,
        "sha256": {},
        "datasets": datasets,
        "aliases": aliases,
        "alias_sha256": {},
    }
    for name, records in datasets.items():
        payload["sha256"][name] = hashlib.sha256(
            json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode(
                "utf-8"
            )
        ).hexdigest()
    for name, records in aliases.items():
        payload["alias_sha256"][name] = hashlib.sha256(
            json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode(
                "utf-8"
            )
        ).hexdigest()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cldr-common", type=Path, required=True, help="Path to CLDR release-49/common"
    )
    parser.add_argument("--output", type=Path, default=Path("src/datavault/data/cldr-49.json"))
    args = parser.parse_args()
    result = generate(
        args.cldr_common / "main/en.xml",
        args.cldr_common / "supplemental/supplementalData.xml",
        args.cldr_common / "supplemental/supplementalMetadata.xml",
        args.output,
    )
    print(
        "Generated CLDR", VERSION, {name: len(items) for name, items in result["datasets"].items()}
    )


if __name__ == "__main__":
    main()
