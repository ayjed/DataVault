from __future__ import annotations

from datetime import date
from pathlib import Path

from datavault.airports import load_ourairports, summarize_airports


def test_summarize_airports(tmp_path: Path) -> None:
    csv_path = tmp_path / "airports.csv"
    csv_path.write_text(
        "id,ident,type,name,latitude_deg,longitude_deg,scheduled_service,iso_country,iata_code\n"
        "1,KJFK,large_airport,JFK,40.63,-73.77,yes,US,JFK\n"
        "2,EGLL,large_airport,Heathrow,51.47,-0.46,yes,GB,LHR\n"
        "3,KPRIV,small_airport,Private,40.0,-74.0,no,US,\n",
        encoding="utf-8",
    )
    snap = load_ourairports(csv_path, retrieved_at=date(2026, 12, 17))
    summary = summarize_airports(snap)
    assert summary["total"] == 3
    assert summary["scheduled_service"] == 2
    assert summary["by_country"] == {"US": 2, "GB": 1}
    assert summary["by_type"] == {"large_airport": 2, "small_airport": 1}
