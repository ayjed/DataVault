# DataVault

DataVault is a zero-runtime-dependency Python library for structured records. It starts with typed schemas that validate nested input, report all problems in one pass, and materialize safe defaults without mutating caller data.

## Installation

```bash
pip install datavault-toolkit
```

The PyPI distribution is published as `datavault-toolkit`, while the Python import namespace remains `datavault`.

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

`Schema.validate(record)` returns a tuple of `ValidationIssue` objects with JSON Pointer paths and stable codes. `Schema.load(record)` returns a new mapping with validated defaults, or raises `RecordValidationError` containing every issue. `compare_schemas(old, new)` reports path-addressed breaking and non-breaking changes for schema evolution. Unknown properties are rejected unless `additional_properties=True`.

`from_json_schema` imports the documented JSON Schema subset and expands local, acyclic references into the root `$defs` registry. External or recursive references and validation keywords alongside `$ref` are rejected explicitly. `to_json_schema` emits Draft 2020-12 for contracts representable by `Schema`; unsupported constraints remain errors instead of being dropped.

`from_openapi_schema(document, "User")` imports a named OpenAPI 3.1 `components.schemas` entry through the same JSON Schema subset. It accepts the OAS 3.1 base dialect or JSON Schema Draft 2020-12, resolves local component references, and rejects unsupported dialects. OpenAPI operations, remote references, and unsupported schema keywords are outside this adapter.

JSON Schema property `const` and `enum` constraints use JSON value equality, so booleans remain distinct from numbers while `1` and `1.0` compare as JSON numbers. `const` and `enum` assertions at the root object are rejected because `Schema` models object properties rather than a restriction on the entire record.

`allOf`, `anyOf`, `oneOf` and `not` are supported on object schemas and property schemas. They use conjunction, inclusive disjunction, exclusive disjunction and negation, respectively. Validation reports stable composition issue codes at the relevant pointer; branch-specific diagnostics remain available from the branch schema itself.

## Versioned global references

`territory("NG")`, `language("en")`, and `currency("USD")` provide offline CLDR 49 English names for 295 territories, 668 language identifiers, and 153 current tender currencies. `datasets()` reports each table's version, source, Unicode-3.0 license, row count, and content digest. This English-only snapshot rejects other locales instead of silently inventing a fallback. CLDR identifiers and names are useful reference metadata; they are not a claim of ISO certification. The upstream license notice is included in the package. See `tools/generate_cldr_snapshot.py` for pinned inputs and integrity checks.

`cldr_alias("language", "iw")` returns CLDR's deprecated-code replacement, reason, version, and license. Territory, script, variant, subdivision, and time-zone aliases are also available. Multi-target aliases return every candidate; DataVault does not select one. Alias data comes from pinned CLDR 49 `supplementalMetadata.xml` and has its own content digest in `datasets()`.

`normalize_locale_tag` validates BCP 47 syntax and normalizes subtag casing (for example, `EN-latn-us` becomes `en-Latn-US`). Deprecated CLDR language aliases resolve only when `resolve_deprecated=True`; ambiguous aliases raise instead of guessing, and legacy aliases remain unchanged.

`timezone("US/Eastern")` resolves an exact IANA time-zone identifier or link to its canonical name; `timezones()` lists all 344 zones and 253 links in tzdb 2026f. The compact public-domain snapshot contains names only. It does not contain offsets, daylight-saving rules, geographic boundaries, or a promise that the host's `zoneinfo` transition data is current. `datasets()` reports its source release, license, record count, and digest. See `tools/generate_iana_timezone_snapshot.py` for pinned source hashes.

## Query and normalization

`get_path(record, "/items/0/name")` reads JSON Pointer paths and returns the `MISSING` sentinel for an absent value, keeping it distinct from JSON `null`. `set_path` performs a copy-on-write nested update with explicit intermediate creation. `filter_records`, explicit `Predicate` operators, stable `sort_records`, `project_record`, `group_records`, and lazy `paginate` work on ordinary records without evaluating query text. `normalize_text` exposes Unicode NFC/NFKC, trimming, whitespace folding, and case folding as opt-in choices. `normalize_keys` applies key normalization recursively, raises on collisions, and can return original key spellings indexed by normalized JSON Pointer. `normalize_decimal` rejects binary floats and scale loss by default, with explicit rounding and `allow_lossy=True` required for those conversions. `normalize_date` accepts canonical ISO dates; `normalize_datetime` requires an explicit timezone for naive values and rejects ambiguous or nonexistent local times. CLDR display-name variants are preserved as display aliases; only stable record codes are used for identifier lookup.

## Streaming interchange

`iter_ndjson` reads records line by line; `iter_json` streams arrays one object at a time (a top-level object is one buffered record). `iter_csv` and `iter_tsv` stream rows, preserve quoted newlines, and convert typed or structured cells conservatively when a `Schema` is provided. Readers reject duplicate JSON keys, malformed shapes and schema violations with line and JSON Pointer details where available. JSON, NDJSON, CSV and TSV readers accept `max_bytes`, `max_record_bytes` and `max_depth` limits; defaults are 64 MiB, 8 MiB, and 128 nested containers. Pass `None` to disable a limit. Writers emit strict UTF-8; filesystem path writes use a temporary sibling and atomic replace by default. CSV/TSV requires explicit columns and uses `\\N` for null, while escaping leading backslashes to preserve literal strings. No reader performs network access.

`to_jsonable` converts dataclasses, TypedDict-compatible mappings, enums, UUIDs, dates/times, tuples, and finite decimals into standard JSON-compatible values. Decimal becomes an exact string to avoid binary-float loss. Bytes are rejected unless the caller explicitly requests base64 encoding. Cycles, non-finite numbers and non-string keys raise `ConversionError` with a JSON Pointer path. JSON and CSV writers use these conversions automatically.

Writer conversion errors retain their original exception type and include a `record` attribute for JSON arrays or `line`, `column`, and `field` attributes for NDJSON and CSV output.

`from_jsonable(value, Type)` performs the reverse operation for typed dataclasses, TypedDicts, collections, unions, enums, UUIDs, dates/times, decimals and explicitly base64-encoded bytes. It rejects unknown record fields and coercive primitive conversions, reporting the failing JSON Pointer. This is a typed conversion helper; use `Schema` when runtime validation of arbitrary mapping records is needed.

## Optional OurAirports import

`load_ourairports(path, retrieved_at=...)` verifies a caller-supplied daily airports CSV and returns its SHA-256, source date, source URL, public-domain status and accuracy caveat. `snapshot.records()` validates identifiers, coordinates, elevations and scheduled-service values while streaming rows; it keeps only the set of seen numeric IDs to catch duplicates. DataVault does not fetch or bundle this large, frequently updated dataset. OurAirports releases the data into the public domain and makes no accuracy or fitness guarantee, so consumers must assess suitability for their use.

Supported constraints include required/nullable fields, defaults, types, choices, numeric bounds, string lengths, array item counts, object property counts, regular-expression patterns, nested schemas, homogeneous arrays, and JSON Schema 2020-12 tuple arrays (`prefixItems`, including constrained or forbidden trailing items). Python `bool` is never accepted as an integer. Numeric bounds reject non-finite values. Defaults are validated and deep-copied before use. `Schema.validate(record)` aggregates all issues in deterministic field order; pass `first_error=True` to stop at the first issue. `Schema.load` accepts the same option. `Schema.validate_flag(record)` returns the JSON Schema flag output `{"valid": true|false}`.

String format assertions are explicit through `Field(str, format=...)` and never coerce values. Supported formats are RFC 3339 date, time, and date-time; exact decimal strings; strict base64; and canonical UUID strings. JSON Schema `format` values are preserved as annotations by default; pass `assert_formats=True` to `from_json_schema` to enable the supported assertions, consistent with the 2020-12 default vocabulary.

For domain rules, register reusable named predicates with `ValidatorRegistry` and pass their immutable definitions in `Field(..., validators=(validator,))`. Failures use stable `validator_<name>` codes and the field's JSON Pointer. Custom Python predicates are not exportable to JSON Schema; export raises rather than dropping them.

Native schemas can also validate already typed Python `date`, `datetime`, `time`, and finite `Decimal` values against inclusive `minimum`/`maximum` bounds. `bytes` fields support `min_length`/`max_length`. These constraints validate existing values and do not parse or coerce JSON strings; use `from_jsonable` for explicit typed conversion first.

## Development

```console
python -m pip install -e .[dev]
python -m pytest
ruff check .
mypy src/datavault
```

MIT licensed. See the [development backlog](ROADMAP.md), [changelog](CHANGELOG.md), and [release procedure](RELEASING.md).

## CLI Usage

```bash
python -m datavault.cli infer data.jsonl
python -m datavault.cli profile data.jsonl
python -m datavault.cli summary data.jsonl
python -m datavault.cli validate data.jsonl --schema schema.json
python -m datavault.cli mask data.jsonl --rule email=partial_email
python -m datavault.cli reconcile left.jsonl right.jsonl --key id
python -m datavault.cli convert data.ndjson data.json
python -m datavault.cli convert data.csv data.ndjson
python -m datavault.cli hash data.jsonl
```

## Extended Capabilities

- **Validation & Contracts**: `Schema.iter_validate`, `Schema.validate_many`, `builtin_validators`, `DataContract.validate_batch`, `is_backward_compatible`, `compatibility_to_dict`, `infer_schema_with_constraints`, `coerce_stream`, `to_openapi_schema`.
- **Reference Datasets**: `list_territories`, `list_languages`, `list_currencies`, `resolve_cldr_alias`, `dataset_by_name`, `search_references`, `is_valid_timezone`, `canonical_timezone`, `list_timezones`, `timezone_links`, `timezone_groups`, `parse_locale_tag`, `match_locale`, `canonicalize_locale_tag`, `filter_airports`.
- **Interoperability**: `iter_ndjson_with_meta`, `convert_record`, `detect_format`, `read_records`, `write_records`, `flatten_records`, `unflatten_records`, `to_columns`, `from_columns`, `has_path`, `delete_path`, `dataset_to_markdown`, `profile_to_markdown`.
- **Analytics & Quality**: `numeric_summary`, `top_k_values`, `value_distribution`, `rollup_counts`, `pivot_counts`, `detect_iqr_anomalies`, `pearson_correlation`, `compare_summaries`, `reconcile_to_dict`, `field_quality_scores`, `MetricsCollector`.
- **Streaming**: `Pipeline.take`, `Pipeline.skip`, `Pipeline.tap`, `Pipeline.fill_na`, `Pipeline.sort_by`, `Pipeline.to_csv`, `anti_join`, `semi_join`, `distinct_values`, `count_records`, `window_aggregate`, `iter_every_nth`, `bernoulli_sample`, `chunk_records`, `round_robin_partition`.
- **SQLite & Governance**: `create_sqlite_table_from_schema`, `sqlite_transaction`, `table_exists`, `count_sqlite_rows`, `iter_sqlite_table`, `upsert_sqlite_table`, `query_sqlite_table`, `write_sqlite_batches`, `validate_sqlite_foreign_keys`, `apply_cdc_to_sqlite`, `SnapshotStore`, `AuditLog`, `build_provenance_manifest`.
- **Security & Resilience**: `is_safe_http_url`, `sanitize_filename`, `safe_join`, `pseudonymize_value`, `redact_secrets`, `SecretStr`, `require_env`, `get_env_int`, `get_env_bool`, `retry_with_backoff`, `TokenBucket`, `verify_sha256_bytes`, `BoundedCache`.
