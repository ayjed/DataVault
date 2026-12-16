from __future__ import annotations

import hashlib
from datetime import date
from decimal import Decimal

import pytest

from datavault import ACCURACY_NOTE, DATA_LICENSE, Airport, DataFormatError, load_ourairports

HEADER = (
    "id,ident,type,name,latitude_deg,longitude_deg,elevation_ft,iso_country,iso_region,"
    "municipality,scheduled_service,iata_code,gps_code\n"
)


def test_ourairports_snapshot_verifies_provenance_and_streams_records(tmp_path) -> None:
    source = (
        HEADER + '1,FAKE,small_airport,"Test, Airport",6.5,3.4,42.25,NG,NG-LA,Lagos,yes,LOS,DNMM\n'
    )
    path = tmp_path / "airports.csv"
    path.write_text(source, encoding="utf-8", newline="")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    snapshot = load_ourairports(path, retrieved_at=date(2026, 12, 15), sha256=digest.upper())
    assert snapshot.sha256 == digest
    assert snapshot.retrieved_at == date(2026, 12, 15)
    assert snapshot.license == DATA_LICENSE == "Public Domain"
    assert snapshot.accuracy_note == ACCURACY_NOTE
    assert list(snapshot.records()) == [
        Airport(
            1,
            "FAKE",
            "small_airport",
            "Test, Airport",
            6.5,
            3.4,
            Decimal("42.25"),
            "NG",
            "NG-LA",
            "Lagos",
            True,
            "LOS",
            "DNMM",
        )
    ]


def test_ourairports_rejects_bad_expected_digest_headers_and_coordinates(tmp_path) -> None:
    path = tmp_path / "airports.csv"
    path.write_text(HEADER, encoding="utf-8")
    with pytest.raises(ValueError, match="SHA-256"):
        load_ourairports(path, retrieved_at=date(2026, 12, 16), sha256="0" * 64)
    path.write_text("id,name\n1,Airport\n", encoding="utf-8")
    with pytest.raises(DataFormatError, match="missing required columns"):
        list(load_ourairports(path, retrieved_at=date(2026, 12, 16)).records())
    path.write_text(
        HEADER + "1,FAKE,small_airport,Airport,91,0,,NG,NG-LA,Lagos,no,,\n", encoding="utf-8"
    )
    with pytest.raises(DataFormatError, match="latitude"):
        list(load_ourairports(path, retrieved_at=date(2026, 12, 16)).records())


def test_ourairports_rejects_duplicate_ids_and_invalid_service_flags(tmp_path) -> None:
    path = tmp_path / "airports.csv"
    row = "1,FAKE,small_airport,Airport,0,0,,NG,NG-LA,Lagos,yes,,\n"
    path.write_text(HEADER + row + row, encoding="utf-8")
    with pytest.raises(DataFormatError, match="unique"):
        list(load_ourairports(path, retrieved_at=date(2026, 12, 16)).records())
    path.write_text(HEADER + row.replace(",yes,", ",sometimes,"), encoding="utf-8")
    with pytest.raises(DataFormatError, match="yes or no"):
        list(load_ourairports(path, retrieved_at=date(2026, 12, 16)).records())
