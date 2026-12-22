from __future__ import annotations

import io
import json
from decimal import Decimal
from pathlib import Path

import pytest

from datavault import (
    DataFormatError,
    Field,
    Schema,
    SourceRecord,
    count_ndjson_records,
    iter_csv,
    iter_json,
    iter_ndjson,
    iter_ndjson_with_meta,
    iter_tsv,
    write_csv,
    write_json,
    write_ndjson,
    write_tsv,
)

PERSON = Schema(
    {
        "name": Field(str, min_length=1),
        "age": Field(int, minimum=0),
        "active": Field(bool),
        "nickname": Field(str, nullable=True, required=False),
        "meta": Field(dict),
    }
)


def test_json_reader_checks_duplicates_shape_and_schema() -> None:
    assert list(
        iter_json(io.StringIO('{"name":"Ada","age":37,"active":true,"meta":{}}'), schema=PERSON)
    ) == [{"name": "Ada", "age": 37, "active": True, "meta": {}}]
    assert len(list(iter_json(io.StringIO('[{"x":1},{"x":2}]')))) == 2
    with pytest.raises(DataFormatError, match="duplicate"):
        list(iter_json(io.StringIO('{"x":1,"x":2}')))
    with pytest.raises(DataFormatError, match="line 2, column 8") as error:
        list(iter_json(io.StringIO('{\n  "x": }')))
    assert (error.value.line, error.value.column) == (2, 8)
    with pytest.raises(DataFormatError, match="top-level"):
        list(iter_json(io.StringIO("null")))
    with pytest.raises(DataFormatError, match="non-standard"):
        list(iter_json(io.StringIO('{"value":NaN}')))
    with pytest.raises(DataFormatError, match="record 0"):
        list(iter_json(io.StringIO('[{"name":"","age":-1,"active":1,"meta":{}}]'), schema=PERSON))


def test_ndjson_is_lazy_line_addressed_and_rejects_nonstandard_values() -> None:
    rows = iter_ndjson(io.StringIO('{"x":1}\n\n{"x":2}\n'))
    assert next(rows) == {"x": 1}
    assert next(rows) == {"x": 2}
    with pytest.raises(DataFormatError, match="line 2"):
        list(iter_ndjson(io.StringIO('{"x":1}\n{bad}\n')))
    with pytest.raises(DataFormatError, match="line 1"):
        list(iter_ndjson(io.StringIO('{"x":NaN}\n')))
    with pytest.raises(DataFormatError, match="line 1"):
        list(iter_ndjson(io.StringIO('{"x":1,"x":2}\n')))


def test_csv_schema_conversion_and_quoted_cells_round_trip() -> None:
    record = {
        "name": "Ada, Lovelace\nAnalyst",
        "age": 37,
        "active": True,
        "nickname": None,
        "meta": {"city": "London"},
    }
    stream = io.StringIO()
    write_csv([record], stream, columns=["name", "age", "active", "nickname", "meta"], atomic=False)
    loaded = list(iter_csv(io.StringIO(stream.getvalue()), schema=PERSON))
    assert loaded == [record]

    collision = io.StringIO()
    write_csv([{"value": r"\N", "null": None}], collision, columns=["value", "null"], atomic=False)
    assert list(iter_csv(io.StringIO(collision.getvalue()))) == [{"value": r"\N", "null": None}]


def test_csv_reports_headers_shapes_conversions_and_schema_errors() -> None:
    with pytest.raises(DataFormatError, match="unique"):
        list(iter_csv(io.StringIO("x,x\n1,2\n")))
    with pytest.raises(DataFormatError, match="more columns"):
        list(iter_csv(io.StringIO("x\ny,z\n")))
    with pytest.raises(DataFormatError, match="fewer columns"):
        list(iter_csv(io.StringIO("x,y\n1\n")))
    with pytest.raises(DataFormatError, match="cannot convert") as error:
        list(iter_csv(io.StringIO("age\nold\n"), schema=Schema({"age": Field(int)})))
    assert (error.value.line, error.value.column, error.value.field) == (2, 1, "age")
    with pytest.raises(DataFormatError, match="cannot convert"):
        list(iter_csv(io.StringIO("active\n1\n"), schema=Schema({"active": Field(bool)})))
    with pytest.raises(DataFormatError, match="line 2, column 1") as error:
        list(iter_csv(io.StringIO("age\n-2\n"), schema=Schema({"age": Field(int, minimum=0)})))
    assert (error.value.line, error.value.column, error.value.field) == (2, 1, "age")
    nested = Schema({"meta": Field(schema=Schema({"city": Field(str)}))})
    assert list(iter_csv(io.StringIO('meta\n"{""city"":""Lagos""}"\n'), schema=nested)) == [
        {"meta": {"city": "Lagos"}}
    ]


def test_json_and_ndjson_writers_stream_and_fail_atomically(tmp_path) -> None:
    values = [{"city": "Lagos"}, {"city": "Montréal"}]
    as_json = io.StringIO()
    write_json(iter(values), as_json, atomic=False)
    assert list(iter_json(io.StringIO(as_json.getvalue()))) == values
    as_lines = io.StringIO()
    write_ndjson(iter(values), as_lines, atomic=False)
    assert list(iter_ndjson(io.StringIO(as_lines.getvalue()))) == values
    with pytest.raises(TypeError, match="non-finite"):
        write_json([{"value": float("nan")}], io.StringIO(), atomic=False)
    with pytest.raises(TypeError, match="not a string"):
        write_ndjson([{1: "bad"}], io.StringIO(), atomic=False)

    with pytest.raises(TypeError, match="record 2") as json_error:
        write_json([{"ok": True}, {"bad": float("nan")}], io.StringIO(), atomic=False)
    assert json_error.value.record == 2
    with pytest.raises(TypeError, match="line 2") as ndjson_error:
        write_ndjson([{"ok": True}, {"bad": float("nan")}], io.StringIO(), atomic=False)
    assert ndjson_error.value.line == 2
    with pytest.raises(TypeError, match="line 3, column 2") as csv_error:
        write_csv(
            [{"ok": "valid"}, {"value": float("nan")}],
            io.StringIO(),
            columns=["ok", "value"],
            atomic=False,
        )
    assert (csv_error.value.line, csv_error.value.column, csv_error.value.field) == (
        3,
        2,
        "value",
    )

    target = tmp_path / "records.json"
    target.write_text('[{"old":true}]', encoding="utf-8")

    def fail_after_one():
        yield {"ok": True}
        raise RuntimeError("upstream failed")

    with pytest.raises(RuntimeError, match="upstream"):
        write_json(fail_after_one(), target)
    assert json.loads(target.read_text(encoding="utf-8")) == [{"old": True}]


def test_csv_writer_formats_decimal_cells_without_float_loss() -> None:
    stream = io.StringIO()
    write_csv(
        [{"amount": Decimal("12345678901234567890.123")}], stream, columns=["amount"], atomic=False
    )
    assert list(iter_csv(io.StringIO(stream.getvalue()))) == [
        {"amount": "12345678901234567890.123"}
    ]


def test_tsv_round_trip_preserves_quotes_newlines_and_schema_types() -> None:
    record = {"name": "Ada\tLovelace\nAnalyst", "age": 37, "active": True}
    stream = io.StringIO()
    write_tsv([record], stream, columns=["name", "age", "active"], atomic=False)
    assert list(
        iter_tsv(
            io.StringIO(stream.getvalue()),
            schema=Schema({"name": Field(str), "age": Field(int), "active": Field(bool)}),
        )
    ) == [record]
    with pytest.raises(DataFormatError) as error:
        list(iter_tsv(io.StringIO("x\tx\n1\t2\n")))
    assert error.value.format == "TSV"


def test_streaming_readers_enforce_input_record_and_depth_limits() -> None:
    with pytest.raises(DataFormatError, match="input byte limit"):
        list(iter_json(io.StringIO('[{"x":1},{"x":2}]'), max_bytes=8))
    with pytest.raises(DataFormatError, match="record byte limit"):
        list(iter_json(io.StringIO('[{"value":"long"}]'), max_record_bytes=8))
    with pytest.raises(DataFormatError, match="nesting depth"):
        list(iter_json(io.StringIO('[{"a":{"b":1}}]'), max_depth=1))
    with pytest.raises(DataFormatError, match="record byte limit"):
        list(iter_ndjson(io.StringIO('{"value":"long"}\n'), max_record_bytes=8))
    with pytest.raises(DataFormatError, match="record byte limit"):
        list(iter_csv(io.StringIO("a\nlong\n"), max_record_bytes=4))


def test_json_array_iteration_yields_before_reading_the_entire_stream() -> None:
    class GuardedStream(io.StringIO):
        def __init__(self, value: str) -> None:
            super().__init__(value)
            self.characters_read = 0

        def read(self, size: int = -1) -> str:
            result = super().read(size)
            self.characters_read += len(result)
            return result

    stream = GuardedStream('[{"id":1},' + ('{"padding":true},' * 40) + '{"id":2}]')
    records = iter_json(stream)
    assert next(records) == {"id": 1}
    assert stream.characters_read < 40


def test_data_format_error_includes_record_coordinate() -> None:
    err = DataFormatError("JSON", "bad value", line=3, column=5, field="age", record=2)
    assert str(err) == "JSON on line 3, column 5 (field 'age') (record 2): bad value"


def test_limit_and_delimiter_validation() -> None:
    for bad_limit in (0, -1, True, False):
        with pytest.raises(ValueError, match="positive integer"):
            list(iter_json(io.StringIO("{}"), max_bytes=bad_limit))
        with pytest.raises(ValueError, match="positive integer"):
            list(iter_ndjson(io.StringIO("{}\n"), max_record_bytes=bad_limit))
        with pytest.raises(ValueError, match="positive integer"):
            list(iter_csv(io.StringIO("a\n1\n"), max_depth=bad_limit))
    with pytest.raises(ValueError, match="platform maximum"):
        list(iter_csv(io.StringIO("a\n1\n"), max_record_bytes=2_147_483_648))
    with pytest.raises(ValueError, match="delimiter"):
        list(iter_csv(io.StringIO("a\n1\n"), delimiter="::"))
    with pytest.raises(ValueError, match="columns"):
        write_csv([], io.StringIO(), columns=[], atomic=False)
    with pytest.raises(ValueError, match="columns"):
        write_csv([], io.StringIO(), columns=["a", "a"], atomic=False)
    with pytest.raises(ValueError, match="columns"):
        write_csv([], io.StringIO(), columns=[""], atomic=False)
    with pytest.raises(ValueError, match="delimiter"):
        write_csv([], io.StringIO(), columns=["a"], delimiter="||", atomic=False)
    with pytest.raises(ValueError, match="atomic writes"):
        write_json([], io.StringIO(), atomic=True)


def test_json_malformed_shapes_escapes_and_diagnostics() -> None:
    # Empty array, trailing content after object/empty array/non-empty array
    assert list(iter_json(io.StringIO("  []  "))) == []
    with pytest.raises(DataFormatError, match="after the object"):
        list(iter_json(io.StringIO('{"a":1} {"b":2}')))
    with pytest.raises(DataFormatError, match="after the array"):
        list(iter_json(io.StringIO("[] extra")))
    with pytest.raises(DataFormatError, match="after the array"):
        list(iter_json(io.StringIO('[{"a":1}] 123')))
    with pytest.raises(DataFormatError, match="expected ',' or ']'"):
        list(iter_json(io.StringIO('[{"a":1} {"a":2}]')))
    with pytest.raises(DataFormatError, match="unterminated object"):
        list(iter_json(io.StringIO('{"a":1')))
    with pytest.raises(DataFormatError, match="must be an object"):
        list(iter_json(io.StringIO("[1]")))

    # Escaped quotes and backslashes inside strings do not corrupt depth tracking
    assert list(iter_json(io.StringIO(r'{"s":"a\\\"b{}[]"}'))) == [{"s": r'a\"b{}[]'}]

    # Array schema error preserves column/field diagnostics alongside record index
    with pytest.raises(DataFormatError, match="record 0") as err:
        list(iter_json(io.StringIO('[{"name":"","age":1,"active":true,"meta":{}}]'), schema=PERSON))
    assert err.value.field == "name"
    assert err.value.line == 1


def test_ndjson_malformed_lines_meta_count_and_roundtrip(tmp_path: Path) -> None:
    target = tmp_path / "records.ndjson"
    rows = [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}]
    write_ndjson(rows, target, atomic=False)
    assert list(iter_ndjson(target)) == rows

    # count_ndjson_records & iter_ndjson_with_meta
    meta_path = tmp_path / "meta.ndjson"
    meta_path.write_text('{"id": 1}\n\n{"id": 2}\n{"id": 3}\n', encoding="utf-8")
    assert count_ndjson_records(meta_path) == 3
    assert list(iter_ndjson_with_meta(meta_path)) == [
        SourceRecord(row_number=1, line_number=1, data={"id": 1}),
        SourceRecord(row_number=2, line_number=3, data={"id": 2}),
        SourceRecord(row_number=3, line_number=4, data={"id": 3}),
    ]

    # Non-object, depth limit, record/input byte limits, escaped strings in depth check
    with pytest.raises(DataFormatError, match="must be an object"):
        list(iter_ndjson(io.StringIO("[1,2]\n")))
    with pytest.raises(DataFormatError, match="nesting depth"):
        list(iter_ndjson(io.StringIO('{"a":{"b":1}}\n'), max_depth=1))
    with pytest.raises(DataFormatError, match="input byte limit"):
        list(iter_ndjson(io.StringIO('{"a":1}\n{"b":2}\n'), max_bytes=10))
    assert list(iter_ndjson(io.StringIO(r'{"s":"a\\\"{{{["}' + "\n"), max_depth=1)) == [
        {"s": r'a\"{{{['}
    ]
    with pytest.raises(DataFormatError, match="record byte limit"):
        list(iter_ndjson_with_meta(io.StringIO('{"value":"long"}\n'), max_record_bytes=8))
    with pytest.raises(DataFormatError, match="line 2"):
        list(iter_ndjson_with_meta(io.StringIO('{"ok":1}\n{bad}\n')))


def test_encoding_errors_raise_data_format_error(tmp_path: Path) -> None:
    bad_utf8 = tmp_path / "bad.bin"
    bad_utf8.write_bytes(b"\xff\xfe")
    with pytest.raises(DataFormatError, match="invalid UTF-8"):
        list(iter_json(bad_utf8))
    with pytest.raises(DataFormatError, match="invalid UTF-8"):
        list(iter_ndjson(bad_utf8))
    with pytest.raises(DataFormatError, match="invalid UTF-8"):
        list(iter_csv(bad_utf8))
    with pytest.raises(DataFormatError, match="invalid UTF-8"):
        list(iter_tsv(bad_utf8))

    # Lone surrogates from in-memory TextIO streams
    with pytest.raises(DataFormatError, match="invalid Unicode"):
        list(iter_json(io.StringIO('{"s":"\ud800"}')))
    with pytest.raises(DataFormatError, match="invalid Unicode"):
        list(iter_ndjson(io.StringIO('{"s":"\ud800"}\n')))
    with pytest.raises(DataFormatError, match="invalid Unicode"):
        list(iter_csv(io.StringIO("s\n\ud800\n")))


def test_csv_tsv_edge_cases_types_and_limits() -> None:
    # Empty file & oversized header & malformed quotes (header and body)
    with pytest.raises(DataFormatError, match="missing header"):
        list(iter_csv(io.StringIO("")))
    with pytest.raises(DataFormatError, match="record byte limit"):
        list(iter_csv(io.StringIO("aaa,bbb,ccc\n1,2,3\n"), max_record_bytes=6))
    with pytest.raises(DataFormatError, match="field larger than field limit"):
        list(iter_csv(io.StringIO("very_long_header\n1\n"), max_record_bytes=5))
    with pytest.raises(DataFormatError) as header_err:
        list(iter_csv(io.StringIO('"unterminated\n')))
    assert header_err.value.format == "CSV"
    with pytest.raises(DataFormatError) as body_err:
        list(iter_csv(io.StringIO('name\n"unterminated\n')))
    assert body_err.value.format == "CSV"
    with pytest.raises(DataFormatError) as tsv_err:
        list(iter_tsv(io.StringIO('a\tb\n"bad\t2\n')))
    assert tsv_err.value.format == "TSV"

    # Typed conversions: bool false, finite/non-finite float, finite/non-finite/invalid Decimal
    typed = Schema(
        {
            "flag": Field(bool),
            "ratio": Field(float),
            "amount": Field(Decimal),
            "tags": Field(items=Field(str)),
            "raw_list": Field(list),
            "raw_dict": Field(dict),
        }
    )
    rows = list(
        iter_csv(
            io.StringIO(
                "flag,ratio,amount,tags,raw_list,raw_dict\n"
                'false,2.5,10.25,"[""a""]","[1,2]","{""k"":1}"\n'
            ),
            schema=typed,
        )
    )
    assert rows == [
        {
            "flag": False,
            "ratio": 2.5,
            "amount": Decimal("10.25"),
            "tags": ["a"],
            "raw_list": [1, 2],
            "raw_dict": {"k": 1},
        }
    ]
    with pytest.raises(DataFormatError, match="cannot convert"):
        list(iter_csv(io.StringIO("r\nnan\n"), schema=Schema({"r": Field(float)})))
    with pytest.raises(DataFormatError, match="cannot convert"):
        list(iter_csv(io.StringIO("r\ninf\n"), schema=Schema({"r": Field(float)})))
    with pytest.raises(DataFormatError, match="cannot convert"):
        list(iter_csv(io.StringIO("a\nnot-a-decimal\n"), schema=Schema({"a": Field(Decimal)})))
    with pytest.raises(DataFormatError, match="cannot convert"):
        list(iter_csv(io.StringIO("a\nNaN\n"), schema=Schema({"a": Field(Decimal)})))
    with pytest.raises(DataFormatError, match="cannot convert"):
        list(iter_csv(io.StringIO("a\nInfinity\n"), schema=Schema({"a": Field(Decimal)})))

    # Structured cell errors and depth enforcement (both schema/items and plain dict/list)
    with pytest.raises(DataFormatError, match="nesting depth"):
        list(
            iter_csv(
                io.StringIO('meta\n"{""a"":{""b"":1}}"\n'),
                schema=Schema({"meta": Field(schema=Schema({"a": Field(dict)}))}),
                max_depth=1,
            )
        )
    with pytest.raises(DataFormatError, match="JSON value"):
        list(
            iter_csv(
                io.StringIO("tags\nnot-json\n"),
                schema=Schema({"tags": Field(items=Field(str))}),
            )
        )
    with pytest.raises(DataFormatError, match="must contain a list"):
        list(
            iter_csv(
                io.StringIO('tags\n"{""a"":1}"\n'),
                schema=Schema({"tags": Field(items=Field(str))}),
            )
        )
    with pytest.raises(DataFormatError, match="nesting depth"):
        list(
            iter_csv(
                io.StringIO('meta\n"{""a"":{""b"":1}}"\n'),
                schema=Schema({"meta": Field(dict)}),
                max_depth=1,
            )
        )
    with pytest.raises(DataFormatError, match="cannot convert"):
        list(iter_csv(io.StringIO('meta\n"[1,2]"\n'), schema=Schema({"meta": Field(dict)})))


def test_writers_reject_non_mappings_and_non_string_nested_keys() -> None:
    with pytest.raises(TypeError, match="record 1") as json_err:
        write_json(["not-a-mapping"], io.StringIO(), atomic=False)  # type: ignore[list-item]
    assert json_err.value.record == 1
    with pytest.raises(TypeError, match="line 1") as ndjson_err:
        write_ndjson(["not-a-mapping"], io.StringIO(), atomic=False)  # type: ignore[list-item]
    assert ndjson_err.value.line == 1
    with pytest.raises(TypeError, match="line 2") as csv_err:
        write_csv(["not-a-mapping"], io.StringIO(), columns=["a"], atomic=False)  # type: ignore[list-item]
    assert csv_err.value.line == 2
    with pytest.raises(TypeError, match="object key 1 is not a string"):
        write_json([{"items": [{1: "bad"}]}], io.StringIO(), atomic=False)
