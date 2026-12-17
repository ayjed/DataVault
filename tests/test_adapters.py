"""Tests for optional pandas, Polars, and Apache Arrow adapters."""

from __future__ import annotations

import importlib.util

import pytest

from datavault.adapters import (
    from_arrow,
    from_pandas,
    from_polars,
    to_arrow,
    to_pandas,
    to_polars,
)
from datavault.schema import Field, Schema


def test_pandas_adapter() -> None:
    if importlib.util.find_spec("pandas") is None:
        with pytest.raises(ImportError, match="pandas"):
            to_pandas([{"id": 1}])
        with pytest.raises(ImportError, match="pandas"):
            from_pandas(None)
    else:
        rows = [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}]
        df = to_pandas(rows)
        assert from_pandas(df) == rows


def test_polars_adapter() -> None:
    if importlib.util.find_spec("polars") is None:
        with pytest.raises(ImportError, match="polars"):
            to_polars([{"id": 1}])
        with pytest.raises(ImportError, match="polars"):
            from_polars(None)
    else:
        rows = [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}]
        df = to_polars(rows)
        assert from_polars(df) == rows


def test_arrow_adapter() -> None:
    if importlib.util.find_spec("pyarrow") is None:
        with pytest.raises(ImportError, match="pyarrow"):
            to_arrow([{"id": 1}])
        with pytest.raises(ImportError, match="pyarrow"):
            from_arrow(None)
    else:
        rows = [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}]
        table = to_arrow(rows)
        assert from_arrow(table) == rows


def test_adapter_schema_validation_before_import(monkeypatch: pytest.MonkeyPatch) -> None:
    class _FakePandas:
        @staticmethod
        def DataFrame(rows: list[dict[str, object]]) -> list[dict[str, object]]:
            return rows

    monkeypatch.setattr("datavault.adapters._require_module", lambda name, extra: _FakePandas)
    schema = Schema({"id": Field(int, required=True)})
    assert to_pandas([{"id": 1}], schema=schema) == [{"id": 1}]
    with pytest.raises(ValueError, match="failed schema validation"):
        to_pandas([{"id": "bad"}], schema=schema)
