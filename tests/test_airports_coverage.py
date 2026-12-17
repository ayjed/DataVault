"""Additional coverage tests for datavault.airports."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from datavault.airports import load_ourairports


def test_load_ourairports_from_csv(tmp_path: Path) -> None:
    csv_path = tmp_path / "airports.csv"
    csv_path.write_text(
        "id,ident,type,name,latitude_deg,longitude_deg,scheduled_service,iso_country,iso_region,iata_code\n"
        '1,KJFK,large_airport,"John F Kennedy",40.6398,-73.7789,yes,US,US-NY,JFK\n',
        encoding="utf-8",
    )
    dataset = load_ourairports(csv_path, retrieved_at=date(2026, 12, 17))
    rows = list(dataset.records())
    assert len(rows) == 1
    assert rows[0].ident == "KJFK"
    assert dataset.accuracy_note
