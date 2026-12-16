"""Streaming JSON, NDJSON and schema-guided CSV interchange."""

from __future__ import annotations

import csv
import json
import math
import os
import tempfile
from collections.abc import Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path
from typing import Any, TextIO, cast

from .convert import to_jsonable
from .schema import Field, RecordValidationError, Schema

Source = str | os.PathLike[str] | TextIO
Destination = str | os.PathLike[str] | TextIO


class DataFormatError(ValueError):
    """A parse, shape, or schema error with its source position when known."""

    def __init__(self, format: str, message: str, *, line: int | None = None) -> None:
        self.format = format
        self.line = line
        self.message = message
        location = f" on line {line}" if line is not None else ""
        super().__init__(f"{format}{location}: {message}")


class _DuplicateKey(ValueError):
    pass


def _object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _DuplicateKey(f"duplicate object key {key!r}")
        result[key] = value
    return result


@contextmanager
def _read(source: Source) -> Iterator[TextIO]:
    if isinstance(source, (str, os.PathLike)):
        with Path(source).open("r", encoding="utf-8", newline="") as stream:
            yield cast(TextIO, stream)
    else:
        yield source


@contextmanager
def _write(destination: Destination, *, atomic: bool) -> Iterator[TextIO]:
    if not isinstance(destination, (str, os.PathLike)):
        if atomic:
            raise ValueError("atomic writes require a filesystem path")
        yield destination
        return
    path = Path(destination)
    if not atomic:
        with path.open("w", encoding="utf-8", newline="") as stream:
            yield stream
        return
    temporary: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as stream:
            temporary = stream.name
            yield cast(TextIO, stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        temporary = None
    finally:
        if temporary is not None:
            Path(temporary).unlink(missing_ok=True)


def _load_record(
    value: Any, schema: Schema | None, format: str, line: int | None
) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise DataFormatError(format, "each record must be an object", line=line)
    if schema is None:
        return value
    try:
        return schema.load(value)
    except RecordValidationError as exc:
        raise DataFormatError(format, str(exc), line=line) from exc


def iter_json(source: Source, *, schema: Schema | None = None) -> Iterator[Mapping[str, Any]]:
    """Read one JSON object or an array of objects (a JSON document is buffered by the parser)."""
    with _read(source) as stream:
        try:
            value = json.load(stream, object_pairs_hook=_object, parse_constant=_reject_constant)
        except json.JSONDecodeError as exc:
            raise DataFormatError("JSON", exc.msg, line=exc.lineno) from exc
        except _DuplicateKey as exc:
            raise DataFormatError("JSON", str(exc)) from exc
        except ValueError as exc:
            raise DataFormatError("JSON", str(exc)) from exc
    if isinstance(value, Mapping):
        yield _load_record(value, schema, "JSON", None)
        return
    if not isinstance(value, list):
        raise DataFormatError("JSON", "top-level value must be an object or array of objects")
    for index, record in enumerate(value):
        try:
            yield _load_record(record, schema, "JSON", None)
        except DataFormatError as exc:
            raise DataFormatError("JSON", f"record {index}: {exc.message}") from exc


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON number {value!r}")


def iter_ndjson(source: Source, *, schema: Schema | None = None) -> Iterator[Mapping[str, Any]]:
    """Parse newline-delimited JSON one line at a time; blank lines are ignored."""
    with _read(source) as stream:
        for line_number, raw in enumerate(stream, start=1):
            if not raw.strip():
                continue
            try:
                value = json.loads(raw, object_pairs_hook=_object, parse_constant=_reject_constant)
            except json.JSONDecodeError as exc:
                raise DataFormatError("NDJSON", exc.msg, line=line_number) from exc
            except (_DuplicateKey, ValueError) as exc:
                raise DataFormatError("NDJSON", str(exc), line=line_number) from exc
            yield _load_record(value, schema, "NDJSON", line_number)


def _convert_csv_value(
    raw: str, field: Field | None, null_token: str, format_name: str, line: int
) -> Any:
    if raw == null_token:
        return None
    if raw.startswith("\\\\"):
        raw = raw[1:]
    if field is None:
        return raw
    if field.schema is not None or field.items is not None:
        try:
            value = json.loads(raw, object_pairs_hook=_object, parse_constant=_reject_constant)
        except (ValueError, json.JSONDecodeError) as exc:
            raise DataFormatError(
                format_name, "expected a JSON value in the structured cell", line=line
            ) from exc
        expected_shape = list if field.items is not None else dict
        if not isinstance(value, expected_shape):
            raise DataFormatError(
                format_name,
                f"structured cell must contain a {expected_shape.__name__}",
                line=line,
            )
        return value
    expected = field.python_type
    if expected is None or expected is str or (isinstance(expected, tuple) and str in expected):
        return raw
    choices = expected if isinstance(expected, tuple) else (expected,)
    for target in choices:
        try:
            if target is bool:
                if raw.lower() == "true":
                    return True
                if raw.lower() == "false":
                    return False
                continue
            if target is int:
                return int(raw)
            if target is float:
                number = float(raw)
                if math.isfinite(number):
                    return number
                continue
            if target is Decimal:
                return Decimal(raw)
            if target in {list, dict} or field.schema is not None or field.items is not None:
                value = json.loads(raw, object_pairs_hook=_object, parse_constant=_reject_constant)
                if isinstance(value, (list, dict)):
                    return value
        except (ValueError, json.JSONDecodeError):
            continue
    raise DataFormatError(format_name, f"cannot convert {raw!r} to {expected}", line=line)


def iter_csv(
    source: Source,
    *,
    schema: Schema | None = None,
    delimiter: str = ",",
    null_token: str = r"\N",
) -> Iterator[Mapping[str, Any]]:
    """Stream CSV rows; schema field types drive conservative scalar/JSON-cell conversion."""
    if len(delimiter) != 1:
        raise ValueError("delimiter must be one character")
    with _read(source) as stream:
        reader = csv.DictReader(stream, delimiter=delimiter, strict=True)
        headers = reader.fieldnames
        if not headers:
            raise DataFormatError("CSV", "missing header row", line=1)
        if any(not name for name in headers) or len(set(headers)) != len(headers):
            raise DataFormatError("CSV", "headers must be non-empty and unique", line=1)
        fields = schema.fields if schema is not None else {}
        try:
            for row in reader:
                line = reader.line_num
                if None in row:
                    raise DataFormatError("CSV", "row has more columns than the header", line=line)
                if any(value is None for value in row.values()):
                    raise DataFormatError("CSV", "row has fewer columns than the header", line=line)
                converted = {
                    key: _convert_csv_value(value, fields.get(key), null_token, "CSV", line)
                    for key, value in row.items()
                }
                yield _load_record(converted, schema, "CSV", line)
        except csv.Error as exc:
            raise DataFormatError("CSV", str(exc), line=reader.line_num or 1) from exc


def _reject_nan(value: Any) -> None:
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("non-finite floats are not valid interoperable JSON")


def _json(value: Any) -> str:
    value = to_jsonable(value)

    def validate(item: Any) -> None:
        if isinstance(item, Mapping):
            if any(not isinstance(key, str) for key in item):
                raise TypeError("JSON object keys must be strings")
            for nested in item.values():
                validate(nested)
        elif isinstance(item, (list, tuple)):
            for nested in item:
                validate(nested)
        else:
            _reject_nan(item)

    validate(value)
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def write_json(
    records: Iterable[Mapping[str, Any]], destination: Destination, *, atomic: bool = True
) -> None:
    """Write a JSON array incrementally; filesystem destinations are atomic by default."""
    with _write(destination, atomic=atomic) as stream:
        stream.write("[")
        first = True
        for record in records:
            if not isinstance(record, Mapping):
                raise TypeError("each JSON record must be a mapping")
            if not first:
                stream.write(",")
            stream.write(_json(record))
            first = False
        stream.write("]\n")


def write_ndjson(
    records: Iterable[Mapping[str, Any]], destination: Destination, *, atomic: bool = True
) -> None:
    """Write one strict UTF-8 JSON object per line without buffering the input."""
    with _write(destination, atomic=atomic) as stream:
        for record in records:
            if not isinstance(record, Mapping):
                raise TypeError("each NDJSON record must be a mapping")
            stream.write(_json(record))
            stream.write("\n")


def _csv_value(value: Any, null_token: str) -> str:
    if value is None:
        return null_token
    converted = to_jsonable(value)
    if isinstance(converted, str):
        result = converted
    elif isinstance(converted, bool):
        result = str(converted).lower()
    elif isinstance(converted, (int, float)):
        result = str(converted)
    elif isinstance(converted, list | dict):
        result = _json(converted)
    else:
        raise TypeError(f"unsupported CSV value: {type(value).__name__}")
    return "\\" + result if result.startswith("\\") else result


def write_csv(
    records: Iterable[Mapping[str, Any]],
    destination: Destination,
    *,
    columns: Sequence[str],
    delimiter: str = ",",
    null_token: str = r"\N",
    atomic: bool = True,
) -> None:
    """Stream CSV with explicit columns and a reversible null/leading-backslash policy."""
    if not columns or len(set(columns)) != len(columns) or any(not column for column in columns):
        raise ValueError("columns must be non-empty and unique")
    if len(delimiter) != 1:
        raise ValueError("delimiter must be one character")
    with _write(destination, atomic=atomic) as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=columns,
            delimiter=delimiter,
            extrasaction="raise",
            lineterminator="\n",
        )
        writer.writeheader()
        for record in records:
            if not isinstance(record, Mapping):
                raise TypeError("each CSV record must be a mapping")
            writer.writerow({key: _csv_value(record.get(key), null_token) for key in columns})
