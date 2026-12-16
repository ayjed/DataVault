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
    write_csv,
    write_json,
    write_ndjson,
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
    with pytest.raises(DataFormatError, match="line 2"):
        list(iter_json(io.StringIO('{\n  "x": }')))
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
    with pytest.raises(DataFormatError, match="cannot convert"):
        list(iter_csv(io.StringIO("age\nold\n"), schema=Schema({"age": Field(int)})))
    with pytest.raises(DataFormatError, match="cannot convert"):
        list(iter_csv(io.StringIO("active\n1\n"), schema=Schema({"active": Field(bool)})))
    with pytest.raises(DataFormatError, match="line 2"):
        list(iter_csv(io.StringIO("age\n-2\n"), schema=Schema({"age": Field(int, minimum=0)})))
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
