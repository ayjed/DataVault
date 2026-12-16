# DataVault

DataVault is a zero-runtime-dependency Python library for structured records. It starts with typed schemas that validate nested input, report all problems in one pass, and materialize safe defaults without mutating caller data.

```python
from datavault import Field, Schema

Address = Schema({"city": Field(str, min_length=1), "country": Field(str, default="NG")})
User = Schema(
    {
        "name": Field(str, min_length=1),
        "age": Field(int, minimum=0),
        "address": Field(dict, schema=Address),
        "tags": Field(list, items=Field(str)),
    }
)

record = User.load({"name": "Ada", "age": 37, "address": {"city": "Lagos"}, "tags": ["member"]})
# address.country is "NG"; the input mapping was not changed.
```

`Schema.validate(record)` returns a tuple of `ValidationIssue` objects with JSON Pointer paths and stable codes. `Schema.load(record)` returns a new mapping with defaults, or raises `RecordValidationError` containing every issue. Unknown properties are rejected unless `additional_properties=True`.

Supported constraints include required/nullable fields, defaults, types, choices, numeric bounds, length bounds, regular-expression patterns, nested schemas, and typed arrays. Python `bool` is never accepted as an integer. Numeric constraints reject non-finite floats.

## Development

```console
python -m pip install -e .[dev]
python -m pytest
ruff check .
mypy src/datavault
```

MIT licensed. See [CHANGELOG.md](CHANGELOG.md).
