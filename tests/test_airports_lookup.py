from __future__ import annotations

from datetime import date
from pathlib import Path

from datavault.airports import airport_by_iata, airport_by_ident, filter_airports, load_ourairports


def test_airports_filter_and_lookup(tmp_path: Path) -> None:
    csv_path = tmp_path / "airports.csv"
    csv_path.write_text(
        "id,ident,type,name,latitude_deg,longitude_deg,scheduled_service,iso_country,iata_code\n"
        "1,KJFK,large_airport,JFK,40.63,-73.77,yes,US,JFK\n"
        "2,EGLL,large_airport,Heathrow,51.47,-0.46,yes,GB,LHR\n"
        "3,KPRIV,small_airport,Private,40.0,-74.0,no,US,\n",
        encoding="utf-8",
    )
    snap = load_ourairports(csv_path, retrieved_at=date(2026, 12, 17))
    us_sched = list(filter_airports(snap, country="us", scheduled_only=True))
    assert [a.ident for a in us_sched] == ["KJFK"]
    assert airport_by_iata(snap, "lhr") is not None
    assert airport_by_ident(snap, "kjfk") is not None
    assert airport_by_iata(snap, "") is None
