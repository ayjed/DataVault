"""TOML, XML, and safe YAML interoperability adapters."""

from __future__ import annotations

import importlib
import sys
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

if sys.version_info >= (3, 11):
    import tomllib as _tomllib
else:  # pragma: no cover
    try:
        _tomllib = importlib.import_module("tomli")
    except ModuleNotFoundError:
        _tomllib = None  # type: ignore[assignment]


def read_toml(text: str) -> dict[str, Any]:
    """Parse a TOML string into a Python dictionary."""
    if _tomllib is None:  # pragma: no cover
        raise ImportError("TOML parsing on Python < 3.11 requires 'tomli'")
    data = _tomllib.loads(text)
    if not isinstance(data, dict):
        raise ValueError("TOML root must be a table")
    return data


def read_yaml_safe(text: str) -> Any:
    """Parse YAML using PyYAML's SafeLoader, preserving scalar type boundaries."""
    try:
        yaml = importlib.import_module("yaml")
    except ModuleNotFoundError as exc:
        raise ImportError("PyYAML is required for YAML interoperability") from exc
    return yaml.safe_load(text)


def write_yaml_safe(data: Any) -> str:
    """Serialize data to YAML using PyYAML's safe_dump."""
    try:
        yaml = importlib.import_module("yaml")
    except ModuleNotFoundError as exc:
        raise ImportError("PyYAML is required for YAML interoperability") from exc
    return str(yaml.safe_dump(data, sort_keys=False, allow_unicode=True))


def xml_to_dict(xml_text: str, *, max_bytes: int = 1_000_000) -> dict[str, Any]:
    """Parse a simple XML document into nested dicts/strings with a size guard."""
    if len(xml_text.encode("utf-8")) > max_bytes:
        raise ValueError(f"XML payload exceeds max_bytes={max_bytes}")
    if "<!DOCTYPE" in xml_text or "<!ENTITY" in xml_text:
        raise ValueError("XML DOCTYPE/ENTITY declarations are rejected for safety")
    root = ET.fromstring(xml_text)
    return {root.tag: _element_to_value(root)}


def _element_to_value(elem: ET.Element) -> Any:
    children = list(elem)
    if not children:
        text = (elem.text or "").strip()
        if elem.attrib:
            result: dict[str, Any] = {f"@{k}": v for k, v in elem.attrib.items()}
            if text:
                result["#text"] = text
            return result
        return text
    grouped: dict[str, Any] = {f"@{k}": v for k, v in elem.attrib.items()}
    for child in children:
        val = _element_to_value(child)
        if child.tag in grouped:
            existing = grouped[child.tag]
            if isinstance(existing, list):
                existing.append(val)
            else:
                grouped[child.tag] = [existing, val]
        else:
            grouped[child.tag] = val
    return grouped


def dict_to_xml(root_tag: str, data: dict[str, Any]) -> str:
    """Serialize a dictionary into an XML string."""
    root = ET.Element(root_tag)
    _populate_element(root, data)
    return ET.tostring(root, encoding="unicode")


def _populate_element(parent: ET.Element, value: Any) -> None:
    if isinstance(value, dict):
        for key, val in value.items():
            if key.startswith("@"):
                parent.set(key[1:], str(val))
            elif key == "#text":
                parent.text = str(val)
            elif isinstance(val, list):
                for item in val:
                    child = ET.SubElement(parent, key)
                    _populate_element(child, item)
            else:
                child = ET.SubElement(parent, key)
                _populate_element(child, val)
    else:
        parent.text = "" if value is None else str(value)


def detect_format(path: str | Path) -> str:
    """Detect data format ('json', 'ndjson', 'csv', or 'tsv') from file extension."""
    suffix = Path(path).suffix.lower()
    if suffix == ".json":
        return "json"
    if suffix in {".ndjson", ".jsonl"}:
        return "ndjson"
    if suffix == ".csv":
        return "csv"
    if suffix == ".tsv":
        return "tsv"
    raise ValueError(f"unsupported file format extension: {suffix!r}")


def read_records(path: str | Path) -> list[dict[str, Any]]:
    """Read records from a JSON, NDJSON, CSV, or TSV file based on extension."""
    from datavault.interchange import iter_csv, iter_json, iter_ndjson, iter_tsv

    fmt = detect_format(path)
    if fmt == "json":
        return [dict(r) for r in iter_json(path)]
    if fmt == "ndjson":
        return [dict(r) for r in iter_ndjson(path)]
    if fmt == "csv":
        return [dict(r) for r in iter_csv(path)]
    return [dict(r) for r in iter_tsv(path)]


def write_records(
    records: Iterable[Mapping[str, Any]],
    path: str | Path,
    *,
    columns: Sequence[str] | None = None,
) -> None:
    """Write records to JSON, NDJSON, CSV, or TSV based on file extension."""
    from datavault.interchange import write_csv, write_json, write_ndjson, write_tsv

    fmt = detect_format(path)
    if fmt == "json":
        write_json(records, path)
    elif fmt == "ndjson":
        write_ndjson(records, path)
    else:
        rows = [dict(r) for r in records]
        cols = list(columns) if columns is not None else (list(rows[0].keys()) if rows else [])
        if fmt == "csv":
            write_csv(rows, path, columns=cols)
        else:
            write_tsv(rows, path, columns=cols)
