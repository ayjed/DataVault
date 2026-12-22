"""Opt-in streaming import for OurAirports snapshots; no large data is bundled."""

from __future__ import annotations

import csv
import hashlib
import math
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from .interchange import DataFormatError

SOURCE_URL = "https://ourairports.com/data/airports.csv"
DATA_LICENSE = "Public Domain"
ACCURACY_NOTE = "Community-maintained reference data; OurAirports provides no accuracy guarantee."


@dataclass(frozen=True, slots=True)
class Airport:
    """A stable subset of an airport record from the OurAirports daily CSV."""

    id: int
    ident: str
    type: str
    name: str
    latitude: float
    longitude: float
    elevation_ft: Decimal | None
    country_code: str | None
    region_code: str | None
    municipality: str | None
    scheduled_service: bool
    iata_code: str | None
    gps_code: str | None


@dataclass(frozen=True, slots=True)
class AirportSnapshot:
    """A user-supplied airport file and its verified provenance metadata."""

    path: Path = field(repr=False)
    retrieved_at: date
    sha256: str
    source_url: str = SOURCE_URL
    license: str = DATA_LICENSE
    accuracy_note: str = ACCURACY_NOTE

    def records(self) -> Iterator[Airport]:
        """Stream validated airport records; source rows are never bundled or cached."""
        seen_ids: set[int] = set()
        required = {
            "id",
            "ident",
            "type",
            "name",
            "latitude_deg",
            "longitude_deg",
            "scheduled_service",
        }
        with self.path.open("r", encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream, strict=True)
            try:
                headers = reader.fieldnames
                if not headers:
                    raise DataFormatError("OurAirports CSV", "missing header row", line=1)
                if len(set(headers)) != len(headers) or any(not header for header in headers):
                    raise DataFormatError(
                        "OurAirports CSV", "headers must be non-empty and unique", line=1
                    )
                missing = required.difference(headers)
                if missing:
                    raise DataFormatError(
                        "OurAirports CSV", f"missing required columns: {sorted(missing)}", line=1
                    )
                for record_number, row in enumerate(reader, start=1):
                    line = reader.line_num
                    if None in row or any(value is None for value in row.values()):
                        raise DataFormatError(
                            "OurAirports CSV", "row column count differs from header", line=line
                        )
                    assert all(isinstance(value, str) for value in row.values())
                    try:
                        airport_id = int(row["id"])
                        latitude = float(row["latitude_deg"])
                        longitude = float(row["longitude_deg"])
                        elevation = _optional_decimal(row.get("elevation_ft"))
                    except (TypeError, ValueError, InvalidOperation) as exc:
                        raise DataFormatError(
                            "OurAirports CSV",
                            f"record {record_number}: invalid numeric value: {exc}",
                        ) from exc
                    if airport_id <= 0 or airport_id in seen_ids:
                        raise DataFormatError(
                            "OurAirports CSV",
                            f"record {record_number}: airport id {airport_id} must be positive "
                            "and unique",
                        )
                    if not math.isfinite(latitude) or not -90 <= latitude <= 90:
                        raise DataFormatError(
                            "OurAirports CSV",
                            f"record {record_number}: latitude must be finite and between "
                            "-90 and 90",
                        )
                    if not math.isfinite(longitude) or not -180 <= longitude <= 180:
                        raise DataFormatError(
                            "OurAirports CSV",
                            f"record {record_number}: longitude must be finite and between "
                            "-180 and 180",
                        )
                    service = row["scheduled_service"].lower()
                    if service not in {"yes", "no"}:
                        raise DataFormatError(
                            "OurAirports CSV",
                            f"record {record_number}: scheduled_service must be yes or no",
                        )
                    seen_ids.add(airport_id)
                    yield Airport(
                        airport_id,
                        row["ident"],
                        row["type"],
                        row["name"],
                        latitude,
                        longitude,
                        elevation,
                        _optional_text(row.get("iso_country")),
                        _optional_text(row.get("iso_region")),
                        _optional_text(row.get("municipality")),
                        service == "yes",
                        _optional_text(row.get("iata_code")),
                        _optional_text(row.get("gps_code")),
                    )
            except csv.Error as exc:
                raise DataFormatError(
                    "OurAirports CSV", str(exc), line=reader.line_num or 1
                ) from exc


def _optional_text(value: str | None) -> str | None:
    return value if value else None


def _optional_decimal(value: str | None) -> Decimal | None:
    if not value:
        return None
    number = Decimal(value)
    if not number.is_finite():
        raise InvalidOperation("elevation must be finite")
    return number


def load_ourairports(
    path: str | Path, *, retrieved_at: date, sha256: str | None = None
) -> AirportSnapshot:
    """Inspect an already downloaded CSV and return source/date/hash metadata plus lazy records.

    The caller controls download and refresh timing. If ``sha256`` is provided,
    it is checked against the file before a snapshot is returned.
    """
    if not isinstance(retrieved_at, date):
        raise TypeError("retrieved_at must be a date")
    file_path = Path(path)
    hasher = hashlib.sha256()
    with file_path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(chunk)
    digest = hasher.hexdigest()
    if sha256 is not None and digest.casefold() != sha256.casefold():
        raise ValueError("OurAirports file SHA-256 does not match the expected digest")
    return AirportSnapshot(file_path, retrieved_at, digest)


def filter_airports(
    snapshot: AirportSnapshot,
    *,
    country: str | None = None,
    kind: str | None = None,
    scheduled_only: bool = False,
) -> Iterator[Airport]:
    """Lazily filter ``snapshot.records()`` by country, airport type, or scheduled service."""
    country_norm = country.upper() if country is not None else None
    for airport in snapshot.records():
        if country_norm is not None and (airport.country_code or "").upper() != country_norm:
            continue
        if kind is not None and airport.type != kind:
            continue
        if scheduled_only and not airport.scheduled_service:
            continue
        yield airport


def airport_by_iata(snapshot: AirportSnapshot, iata_code: str) -> Airport | None:
    """Find the first airport matching ``iata_code`` (case-insensitive) in ``snapshot``."""
    target = iata_code.strip().upper()
    if not target:
        return None
    for airport in snapshot.records():
        if airport.iata_code and airport.iata_code.upper() == target:
            return airport
    return None


def airport_by_ident(snapshot: AirportSnapshot, ident: str) -> Airport | None:
    """Find the airport matching ``ident`` (case-insensitive) in ``snapshot``."""
    target = ident.strip().upper()
    if not target:
        return None
    for airport in snapshot.records():
        if airport.ident.upper() == target:
            return airport
    return None


def summarize_airports(snapshot: AirportSnapshot) -> dict[str, Any]:
    """Summarize airport counts by type and country while preserving snapshot provenance."""
    total = 0
    scheduled = 0
    by_type: dict[str, int] = {}
    by_country: dict[str, int] = {}
    for airport in snapshot.records():
        total += 1
        if airport.scheduled_service:
            scheduled += 1
        by_type[airport.type] = by_type.get(airport.type, 0) + 1
        if airport.country_code:
            by_country[airport.country_code] = by_country.get(airport.country_code, 0) + 1
    return {
        "total": total,
        "scheduled_service": scheduled,
        "by_type": by_type,
        "by_country": by_country,
        "source_url": snapshot.source_url,
        "license": snapshot.license,
        "retrieved_at": snapshot.retrieved_at.isoformat(),
        "sha256": snapshot.sha256,
    }
