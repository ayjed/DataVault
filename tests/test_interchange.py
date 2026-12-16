from __future__ import annotations

import io
import json
from decimal import Decimal

import pytest

from datavault import (
    DataFormatError,
    Field,
    Schema,
    iter_csv,
    iter_json,
    iter_ndjson,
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
