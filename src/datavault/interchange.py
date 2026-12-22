"""Streaming JSON, NDJSON and schema-guided CSV/TSV interchange."""

from __future__ import annotations

import csv
import json
import math
import os
import tempfile
import threading
from collections.abc import Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, TextIO, cast

from .convert import to_jsonable
from .schema import Field, RecordValidationError, Schema

Source = str | os.PathLike[str] | TextIO
Destination = str | os.PathLike[str] | TextIO


class DataFormatError(ValueError):
    """A parse, shape, or schema error with its source position when known."""

    def __init__(
        self,
        format: str,
        message: str,
        *,
        line: int | None = None,
        column: int | None = None,
        field: str | None = None,
        record: int | None = None,
    ) -> None:
        self.format = format
        self.line = line
        self.column = column
        self.field = field
        self.record = record
        self.message = message
        location = f" on line {line}" if line is not None else ""
        if column is not None:
            location += f", column {column}"
        if field is not None:
            location += f" (field {field!r})"
        if record is not None:
            location += f" (record {record})"
        super().__init__(f"{format}{location}: {message}")


class _DuplicateKey(ValueError):
    pass


DEFAULT_MAX_BYTES = 64 * 1024 * 1024
DEFAULT_MAX_RECORD_BYTES = 8 * 1024 * 1024
DEFAULT_MAX_DEPTH = 128
_CSV_LIMIT_LOCK = threading.RLock()


def _check_limit(name: str, value: int | None) -> None:
    if value is not None and (isinstance(value, bool) or value < 1):
        raise ValueError(f"{name} must be a positive integer or None")


class _BoundedLines:
    def __init__(self, stream: TextIO, format_name: str, max_bytes: int | None) -> None:
        self.stream = stream
        self.format_name = format_name
        self.max_bytes = max_bytes
        self.total_bytes = 0
        self.line_bytes: list[int] = []
        self.line_number = 0

    def __iter__(self) -> _BoundedLines:
        return self

    def __next__(self) -> str:
        remaining = -1 if self.max_bytes is None else self.max_bytes - self.total_bytes + 1
        try:
            raw = self.stream.readline(remaining)
        except UnicodeDecodeError as exc:
            raise DataFormatError(
                self.format_name, "input contains invalid UTF-8", line=self.line_number + 1
            ) from exc
        if raw == "":
            raise StopIteration
        try:
            size = len(raw.encode("utf-8"))
        except UnicodeEncodeError as exc:
            raise DataFormatError(
                self.format_name, "input contains invalid Unicode", line=self.line_number + 1
            ) from exc
        self.total_bytes += size
        self.line_bytes.append(size)
        if self.max_bytes is not None and self.total_bytes > self.max_bytes:
            raise DataFormatError(
                self.format_name,
                "input byte limit exceeded",
                line=self.line_number + max(1, raw.count("\n")),
            )
        self.line_number += raw.count("\n") or 1
        return raw

    def bytes_between(self, start_line: int, end_line: int) -> int:
        return sum(self.line_bytes[start_line:end_line])


@contextmanager
def _csv_field_limit(limit: int | None) -> Iterator[None]:
    effective_limit = limit if limit is not None else 2_147_483_647
    if effective_limit > 2_147_483_647:
        raise ValueError("CSV field size limit exceeds the platform maximum")
    with _CSV_LIMIT_LOCK:
        previous = csv.field_size_limit()
        csv.field_size_limit(effective_limit)
        try:
            yield
        finally:
            csv.field_size_limit(previous)


def _json_depth(raw: str) -> int:
    depth = maximum = 0
    in_string = escaped = False
    for char in raw:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char in "[{":
            depth += 1
            maximum = max(maximum, depth)
        elif char in "]}":
            depth -= 1
    return maximum


class _JSONCharacters:
    def __init__(self, stream: TextIO, max_bytes: int | None) -> None:
        self.stream = stream
        self.max_bytes = max_bytes
        self.total_bytes = 0
        self.line = 1

    def read(self) -> str:
        try:
            char = self.stream.read(1)
        except UnicodeDecodeError as exc:
            raise DataFormatError("JSON", "input contains invalid UTF-8", line=self.line) from exc
        if char:
            try:
                self.total_bytes += len(char.encode("utf-8"))
            except UnicodeEncodeError as exc:
                raise DataFormatError(
                    "JSON", "input contains invalid Unicode", line=self.line
                ) from exc
            if self.max_bytes is not None and self.total_bytes > self.max_bytes:
                raise DataFormatError("JSON", "input byte limit exceeded", line=self.line)
            if char == "\n":
                self.line += 1
        return char

    def non_whitespace(self) -> str:
        while True:
            char = self.read()
            if not char or char not in " \t\r\n":
                return char


def _read_json_object(
    reader: _JSONCharacters,
    *,
    first: str,
    max_record_bytes: int | None,
    max_depth: int | None,
) -> tuple[dict[str, Any], int]:
    if first != "{":
        raise DataFormatError("JSON", "each record must be an object", line=reader.line)
    start_line = reader.line
    parts = [first]
    byte_count = 1
    depth = 1
    in_string = False
    escaped = False
    while depth:
        char = reader.read()
        if not char:
            raise DataFormatError("JSON", "unterminated object", line=start_line)
        parts.append(char)
        byte_count += len(char.encode("utf-8"))
        if max_record_bytes is not None and byte_count > max_record_bytes:
            raise DataFormatError("JSON", "record byte limit exceeded", line=start_line)
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char in "{[":
            depth += 1
            if max_depth is not None and depth > max_depth:
                raise DataFormatError("JSON", "maximum nesting depth exceeded", line=reader.line)
        elif char in "}]":
            depth -= 1
    raw = "".join(parts)
    try:
        value = json.loads(raw, object_pairs_hook=_object, parse_constant=_reject_constant)
    except json.JSONDecodeError as exc:
        raise DataFormatError(
            "JSON", exc.msg, line=start_line + exc.lineno - 1, column=exc.colno
        ) from exc
    except (_DuplicateKey, ValueError) as exc:
        raise DataFormatError("JSON", str(exc), line=start_line) from exc
    return cast(dict[str, Any], value), start_line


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
    value: Any,
    schema: Schema | None,
    format: str,
    line: int | None,
    columns: Mapping[str, int] | None = None,
) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise DataFormatError(format, "each record must be an object", line=line)
    if schema is None:
        return value
    try:
        return schema.load(value)
    except RecordValidationError as exc:
        first_path = exc.issues[0].path if exc.issues else ""
        first_token = first_path.partition("/")[2].partition("/")[0]
        field = first_token.replace("~1", "/").replace("~0", "~") if first_token else None
        column = columns.get(field) if columns is not None and field is not None else None
        raise DataFormatError(format, str(exc), line=line, column=column, field=field) from exc


def iter_json(
    source: Source,
    *,
    schema: Schema | None = None,
    max_bytes: int | None = DEFAULT_MAX_BYTES,
    max_record_bytes: int | None = DEFAULT_MAX_RECORD_BYTES,
    max_depth: int | None = DEFAULT_MAX_DEPTH,
) -> Iterator[Mapping[str, Any]]:
    """Stream a JSON object or array of objects with explicit parser limits."""
    _check_limit("max_bytes", max_bytes)
    _check_limit("max_record_bytes", max_record_bytes)
    _check_limit("max_depth", max_depth)
    with _read(source) as stream:
        reader = _JSONCharacters(stream, max_bytes)
        first = reader.non_whitespace()
        if first == "{":
            record, line = _read_json_object(
                reader,
                first=first,
                max_record_bytes=max_record_bytes,
                max_depth=max_depth,
            )
            trailing = reader.non_whitespace()
            if trailing:
                raise DataFormatError(
                    "JSON", "unexpected content after the object", line=reader.line
                )
            yield _load_record(record, schema, "JSON", line)
            return
        if first != "[":
            raise DataFormatError(
                "JSON", "top-level value must be an object or array of objects", line=reader.line
            )
        index = 0
        separator = reader.non_whitespace()
        if separator == "]":
            if reader.non_whitespace():
                raise DataFormatError(
                    "JSON", "unexpected content after the array", line=reader.line
                )
            return
        while True:
            record, line = _read_json_object(
                reader,
                first=separator,
                max_record_bytes=max_record_bytes,
                max_depth=max_depth,
            )
            try:
                yield _load_record(record, schema, "JSON", line)
            except DataFormatError as exc:
                raise DataFormatError(
                    "JSON",
                    f"record {index}: {exc.message}",
                    line=exc.line,
                    column=exc.column,
                    field=exc.field,
                ) from exc
            index += 1
            separator = reader.non_whitespace()
            if separator == "]":
                if reader.non_whitespace():
                    raise DataFormatError(
                        "JSON", "unexpected content after the array", line=reader.line
                    )
                return
            if separator != ",":
                raise DataFormatError("JSON", "expected ',' or ']' after record", line=reader.line)
            separator = reader.non_whitespace()


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON number {value!r}")


def _parse_ndjson_line(
    raw: str,
    line_number: int,
    *,
    schema: Schema | None,
    max_record_bytes: int | None,
    max_depth: int | None,
) -> Mapping[str, Any]:
    if max_record_bytes is not None and len(raw.encode("utf-8")) > max_record_bytes:
        raise DataFormatError("NDJSON", "record byte limit exceeded", line=line_number)
    if max_depth is not None and _json_depth(raw) > max_depth:
        raise DataFormatError("NDJSON", "maximum nesting depth exceeded", line=line_number)
    try:
        value = json.loads(raw, object_pairs_hook=_object, parse_constant=_reject_constant)
    except json.JSONDecodeError as exc:
        raise DataFormatError("NDJSON", exc.msg, line=line_number, column=exc.colno) from exc
    except (_DuplicateKey, ValueError) as exc:
        raise DataFormatError("NDJSON", str(exc), line=line_number) from exc
    return _load_record(value, schema, "NDJSON", line_number)


def iter_ndjson(
    source: Source,
    *,
    schema: Schema | None = None,
    max_bytes: int | None = DEFAULT_MAX_BYTES,
    max_record_bytes: int | None = DEFAULT_MAX_RECORD_BYTES,
    max_depth: int | None = DEFAULT_MAX_DEPTH,
) -> Iterator[Mapping[str, Any]]:
    """Parse NDJSON one bounded line at a time; blank lines are ignored."""
    _check_limit("max_bytes", max_bytes)
    _check_limit("max_record_bytes", max_record_bytes)
    _check_limit("max_depth", max_depth)
    with _read(source) as stream:
        lines = _BoundedLines(stream, "NDJSON", max_bytes)
        for raw in lines:
            if not raw.strip():
                continue
            yield _parse_ndjson_line(
                raw,
                lines.line_number,
                schema=schema,
                max_record_bytes=max_record_bytes,
                max_depth=max_depth,
            )


@dataclass(frozen=True, slots=True)
class SourceRecord:
    """Record paired with its 1-based row and physical line numbers."""

    row_number: int
    line_number: int
    data: Mapping[str, Any]


def iter_ndjson_with_meta(
    source: Source,
    *,
    schema: Schema | None = None,
    max_bytes: int | None = DEFAULT_MAX_BYTES,
    max_record_bytes: int | None = DEFAULT_MAX_RECORD_BYTES,
    max_depth: int | None = DEFAULT_MAX_DEPTH,
) -> Iterator[SourceRecord]:
    """Stream NDJSON records while preserving 1-based row and physical line numbers."""
    _check_limit("max_bytes", max_bytes)
    _check_limit("max_record_bytes", max_record_bytes)
    _check_limit("max_depth", max_depth)
    row_number = 0
    with _read(source) as stream:
        lines = _BoundedLines(stream, "NDJSON", max_bytes)
        for raw in lines:
            if not raw.strip():
                continue
            line_number = lines.line_number
            data = _parse_ndjson_line(
                raw,
                line_number,
                schema=schema,
                max_record_bytes=max_record_bytes,
                max_depth=max_depth,
            )
            row_number += 1
            yield SourceRecord(row_number=row_number, line_number=line_number, data=data)


def count_ndjson_records(
    source: Source,
    *,
    max_bytes: int | None = DEFAULT_MAX_BYTES,
) -> int:
    """Count non-blank NDJSON records in ``source`` without materializing parsed objects."""
    _check_limit("max_bytes", max_bytes)
    count = 0
    with _read(source) as stream:
        lines = _BoundedLines(stream, "NDJSON", max_bytes)
        for raw in lines:
            if raw.strip():
                count += 1
    return count


def _convert_csv_value(
    raw: str,
    field: Field | None,
    null_token: str,
    format_name: str,
    line: int,
    column: int,
    field_name: str,
    max_depth: int | None,
) -> Any:
    if raw == null_token:
        return None
    if raw.startswith("\\\\"):
        raw = raw[1:]
    if field is None:
        return raw
    if field.schema is not None or field.items is not None:
        if max_depth is not None and _json_depth(raw) > max_depth:
            raise DataFormatError(
                format_name, "maximum nesting depth exceeded", line=line,
                column=column, field=field_name
            )
        try:
            value = json.loads(raw, object_pairs_hook=_object, parse_constant=_reject_constant)
        except (ValueError, json.JSONDecodeError) as exc:
            raise DataFormatError(
                format_name, "expected a JSON value in the structured cell", line=line,
                column=column, field=field_name
            ) from exc
        expected_shape = list if field.items is not None else dict
        if not isinstance(value, expected_shape):
            raise DataFormatError(
                format_name,
                f"structured cell must contain a {expected_shape.__name__}",
                line=line,
                column=column,
                field=field_name,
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
                decimal_value = Decimal(raw)
                if decimal_value.is_finite():
                    return decimal_value
                continue
            if target in {list, dict}:
                if max_depth is not None and _json_depth(raw) > max_depth:
                    raise DataFormatError(
                        format_name,
                        "maximum nesting depth exceeded",
                        line=line,
                        column=column,
                        field=field_name,
                    )
                value = json.loads(raw, object_pairs_hook=_object, parse_constant=_reject_constant)
                if isinstance(value, target):
                    return value
        except DataFormatError:
            raise
        except (ValueError, InvalidOperation, json.JSONDecodeError):
            continue
    raise DataFormatError(
        format_name, f"cannot convert {raw!r} to {expected}", line=line,
        column=column, field=field_name
    )


def iter_csv(
    source: Source,
    *,
    schema: Schema | None = None,
    delimiter: str = ",",
    null_token: str = r"\N",
    max_bytes: int | None = DEFAULT_MAX_BYTES,
    max_record_bytes: int | None = DEFAULT_MAX_RECORD_BYTES,
    max_depth: int | None = DEFAULT_MAX_DEPTH,
    _format_name: str = "CSV",
) -> Iterator[Mapping[str, Any]]:
    """Stream bounded CSV rows; schema types drive conservative cell conversion."""
    if len(delimiter) != 1:
        raise ValueError("delimiter must be one character")
    _check_limit("max_bytes", max_bytes)
    _check_limit("max_record_bytes", max_record_bytes)
    _check_limit("max_depth", max_depth)
    with _read(source) as stream:
        bounded = _BoundedLines(stream, _format_name, max_bytes)
        with _csv_field_limit(max_record_bytes):
            reader = csv.DictReader(bounded, delimiter=delimiter, strict=True)
            try:
                headers = reader.fieldnames
                if not headers:
                    raise DataFormatError(_format_name, "missing header row", line=1)
                header_end = bounded.line_number
                if (
                    max_record_bytes is not None
                    and bounded.bytes_between(0, header_end) > max_record_bytes
                ):
                    raise DataFormatError(
                        _format_name, "record byte limit exceeded", line=header_end
                    )
                if any(not name for name in headers) or len(set(headers)) != len(headers):
                    raise DataFormatError(
                        _format_name, "headers must be non-empty and unique", line=1
                    )
                fields = schema.fields if schema is not None else {}
                header_columns = {name: index + 1 for index, name in enumerate(headers)}
                prior_line = header_end
                for row in reader:
                    line = reader.line_num
                    if (
                        max_record_bytes is not None
                        and bounded.bytes_between(prior_line, line) > max_record_bytes
                    ):
                        raise DataFormatError(_format_name, "record byte limit exceeded", line=line)
                    prior_line = line
                    if None in row:
                        raise DataFormatError(
                            _format_name, "row has more columns than the header", line=line
                        )
                    if any(value is None for value in row.values()):
                        raise DataFormatError(
                            _format_name, "row has fewer columns than the header", line=line
                        )
                    converted = {
                        key: _convert_csv_value(
                            value,
                            fields.get(key),
                            null_token,
                            _format_name,
                            line,
                            header_columns[key],
                            key,
                            max_depth,
                        )
                        for key, value in row.items()
                    }
                    yield _load_record(
                        converted,
                        schema,
                        _format_name,
                        line,
                        header_columns,
                    )
            except csv.Error as exc:
                raise DataFormatError(_format_name, str(exc), line=reader.line_num or 1) from exc


def iter_tsv(
    source: Source,
    *,
    schema: Schema | None = None,
    null_token: str = r"\N",
    max_bytes: int | None = DEFAULT_MAX_BYTES,
    max_record_bytes: int | None = DEFAULT_MAX_RECORD_BYTES,
    max_depth: int | None = DEFAULT_MAX_DEPTH,
) -> Iterator[Mapping[str, Any]]:
    """Stream tab-separated records with the same quoting and schema rules as CSV."""
    yield from iter_csv(
        source,
        schema=schema,
        delimiter="\t",
        null_token=null_token,
        max_bytes=max_bytes,
        max_record_bytes=max_record_bytes,
        max_depth=max_depth,
        _format_name="TSV",
    )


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


def _annotate_export_error(
    error: Exception,
    format: str,
    *,
    line: int | None = None,
    column: int | None = None,
    field: str | None = None,
    record: int | None = None,
) -> None:
    """Add source coordinates without changing the exception's public type."""
    error.format = format  # type: ignore[attr-defined]
    error.line = line  # type: ignore[attr-defined]
    error.column = column  # type: ignore[attr-defined]
    error.field = field  # type: ignore[attr-defined]
    error.record = record  # type: ignore[attr-defined]
    parts = [f"line {line}"] if line is not None else []
    if column is not None:
        parts.append(f"column {column}")
    if field is not None:
        parts.append(f"field {field!r}")
    if record is not None:
        parts.append(f"record {record}")
    location = ", ".join(parts)
    error.args = (f"{error} ({format}{': ' + location if location else ''})",)


def write_json(
    records: Iterable[Mapping[str, Any]], destination: Destination, *, atomic: bool = True
) -> None:
    """Write a JSON array incrementally; filesystem destinations are atomic by default."""
    with _write(destination, atomic=atomic) as stream:
        stream.write("[")
        first = True
        for record_number, record in enumerate(records, start=1):
            if not isinstance(record, Mapping):
                error = TypeError("each JSON record must be a mapping")
                _annotate_export_error(error, "JSON", record=record_number)
                raise error
            if not first:
                stream.write(",")
            try:
                encoded = _json(record)
            except (TypeError, ValueError) as exc:
                _annotate_export_error(exc, "JSON", record=record_number)
                raise
            stream.write(encoded)
            first = False
        stream.write("]\n")


def write_ndjson(
    records: Iterable[Mapping[str, Any]], destination: Destination, *, atomic: bool = True
) -> None:
    """Write one strict UTF-8 JSON object per line without buffering the input."""
    with _write(destination, atomic=atomic) as stream:
        for line_number, record in enumerate(records, start=1):
            if not isinstance(record, Mapping):
                error = TypeError("each NDJSON record must be a mapping")
                _annotate_export_error(error, "NDJSON", line=line_number)
                raise error
            try:
                encoded = _json(record)
            except (TypeError, ValueError) as exc:
                _annotate_export_error(exc, "NDJSON", line=line_number)
                raise
            stream.write(encoded)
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
        for line_number, record in enumerate(records, start=2):
            if not isinstance(record, Mapping):
                error = TypeError("each CSV record must be a mapping")
                _annotate_export_error(error, "CSV", line=line_number)
                raise error
            row: dict[str, str] = {}
            for column_number, key in enumerate(columns, start=1):
                try:
                    row[key] = _csv_value(record.get(key), null_token)
                except (TypeError, ValueError) as exc:
                    _annotate_export_error(
                        exc, "CSV", line=line_number, column=column_number, field=key
                    )
                    raise
            writer.writerow(row)


def write_tsv(
    records: Iterable[Mapping[str, Any]],
    destination: Destination,
    *,
    columns: Sequence[str],
    null_token: str = r"\N",
    atomic: bool = True,
) -> None:
    """Write tab-separated records using CSV quoting and null escaping."""
    write_csv(
        records,
        destination,
        columns=columns,
        delimiter="\t",
        null_token=null_token,
        atomic=atomic,
    )
