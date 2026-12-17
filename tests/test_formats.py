"""Tests for TOML, XML, and safe YAML interoperability adapters."""

from __future__ import annotations

import importlib.util

import pytest

from datavault.formats import dict_to_xml, read_toml, read_yaml_safe, write_yaml_safe, xml_to_dict


def test_read_toml() -> None:
    parsed = read_toml('[service]\nname = "datavault"\nport = 8080\n')
    assert parsed == {"service": {"name": "datavault", "port": 8080}}


def test_xml_roundtrip_and_safety_guards() -> None:
    payload = {"user": {"@id": "42", "name": "Alice", "role": ["admin", "dev"]}}
    xml_text = dict_to_xml("root", payload)
    parsed = xml_to_dict(xml_text)
    assert parsed == {"root": payload}

    with pytest.raises(ValueError, match="DOCTYPE"):
        xml_to_dict('<!DOCTYPE foo [<!ENTITY xxe "bar">]><root>&xxe;</root>')

    with pytest.raises(ValueError, match="max_bytes"):
        xml_to_dict("<root>abc</root>", max_bytes=4)


def test_yaml_safe_behavior_or_missing_dependency() -> None:
    has_yaml = importlib.util.find_spec("yaml") is not None
    if has_yaml:
        dumped = write_yaml_safe({"count": 3, "flag": True, "label": "007"})
        loaded = read_yaml_safe(dumped)
        assert loaded == {"count": 3, "flag": True, "label": "007"}
        assert isinstance(loaded["label"], str)
    else:
        with pytest.raises(ImportError, match="PyYAML"):
            read_yaml_safe("a: 1\n")
        with pytest.raises(ImportError, match="PyYAML"):
            write_yaml_safe({"a": 1})
