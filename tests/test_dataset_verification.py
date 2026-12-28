"""Regression checks for the public integrity report and the offline release gate."""

from __future__ import annotations

import hashlib
import io
import json
import tarfile
import zipfile
from pathlib import Path

import pytest

from datavault import references
from datavault.timezones import _catalog as timezone_catalog
from tools.verify_datasets import PINS, verify_dist, verify_file, verify_tree

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "src/datavault/data"
CLDR = "cldr-49.json"
TZDB = "iana-tzdb-2026f.json"


def original(name):
    return ((ROOT if name == "LICENSE" else DATA) / name).read_bytes()


def test_full_checkout_and_crlf():
    verify_tree(ROOT)
    for name in PINS:
        verify_file(name, original(name).replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))


@pytest.mark.parametrize("name", [CLDR, TZDB])
@pytest.mark.parametrize("field", ["source", "version", "source_sha256", "license"])
@pytest.mark.parametrize("missing", [True, False])
def test_provenance_must_match_generator(name, field, missing):
    data = json.loads(original(name))
    if missing:
        del data[field]
    elif field == "source_sha256":
        hashes = data[field]
        hashes[next(iter(hashes))] = "0" * 64
    else:
        data[field] += "-changed"
    with pytest.raises(ValueError, match=field):
        verify_file(name, json.dumps(data).encode())


def test_recomputed_embedded_digest_does_not_authorize_new_data():
    data = json.loads(original(TZDB))
    data["records"][0]["id"] = "Altered"
    encoded = json.dumps(data["records"], sort_keys=True, separators=(",", ":"))
    data["sha256"] = hashlib.sha256(encoded.encode()).hexdigest()
    with pytest.raises(ValueError, match="SHA-256"):
        verify_file(TZDB, (json.dumps(data, sort_keys=True, indent=2) + "\n").encode())


@pytest.mark.parametrize("name", ["LICENSE", "CLDR_LICENSE.txt", "IANA_TZDB_LICENSE.txt"])
def test_complete_notice_is_required(name):
    for replacement in (b"", original(name)[:90], original(name) + b"changed"):
        with pytest.raises(ValueError, match=name):
            verify_file(name, replacement)


@pytest.mark.parametrize(
    "group,key,report",
    [
        ("datasets", "languages", "languages"),
        ("aliases", "zones", "zones_aliases"),
    ],
)
def test_table_corruption_or_omission_is_localized(monkeypatch, group, key, report):
    tables = references._catalog()[group]
    monkeypatch.setitem(tables, key, tables[key][1:])
    result = references.verify_reference_integrity()
    assert result.pop(report) is False
    assert len(result) == 9 and all(result.values())
    monkeypatch.delitem(tables, key)
    assert references.verify_reference_integrity()[report] is False


@pytest.mark.parametrize("field", ["zones", "links", "records", "sha256"])
def test_timezone_integrity_is_computed(monkeypatch, field):
    tzdb = timezone_catalog()
    bad = {"zones": 1, "links": 1, "records": tzdb["records"][1:], "sha256": "0" * 64}
    monkeypatch.setitem(tzdb, field, bad[field])
    assert references.verify_reference_integrity()["timezones"] is False


def make_dist(dist, problem):
    root = "datavault_toolkit-1.0"
    with (
        zipfile.ZipFile(dist / f"{root}-py3-none-any.whl", "w") as wheel,
        tarfile.open(dist / f"{root}.tar.gz", "w:gz") as sdist,
    ):
        for name in PINS:
            wpath = f"datavault/data/{name}"
            spath = f"{root}/src/{wpath}"
            if name == "LICENSE":
                wpath = f"{root}.dist-info/licenses/LICENSE"
                spath = f"{root}/LICENSE"
            blob = original(name)
            if problem == "wrong path" and name == TZDB:
                wpath = f"elsewhere/{name}"
            if problem == "wheel license" and name == "CLDR_LICENSE.txt":
                wheel.writestr(wpath, original("IANA_TZDB_LICENSE.txt"))
            else:
                wheel.writestr(wpath, blob)
            if problem == "sdist missing" and name == "LICENSE":
                continue
            if problem == "sdist license" and name == "IANA_TZDB_LICENSE.txt":
                blob = blob[:45]
            info = tarfile.TarInfo(spath)
            info.size = len(blob)
            sdist.addfile(info, io.BytesIO(blob))
            if problem == "duplicate" and name == CLDR:
                sdist.addfile(info, io.BytesIO(blob))


def test_valid_distribution(tmp_path):
    make_dist(tmp_path, None)
    verify_dist(tmp_path)


@pytest.mark.parametrize(
    "problem",
    [
        "wheel license",
        "sdist license",
        "sdist missing",
        "duplicate",
        "wrong path",
    ],
)
def test_invalid_distribution(tmp_path, problem):
    make_dist(tmp_path, problem)
    with pytest.raises(ValueError):
        verify_dist(tmp_path)


def test_missing_artifacts(tmp_path):
    with pytest.raises(ValueError, match="one wheel"):
        verify_dist(tmp_path)
