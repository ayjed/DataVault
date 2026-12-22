# Changelog

## 0.2.0 — 2026-12-22

First major feature release expanding DataVault from core record validation into a full zero-dependency toolkit for contracts, streaming interchange, reference snapshots, analytics, SQLite integration, and security helpers.

### Added
- **Contracts, schema & JSON Schema 2020-12:**
  - JSON Schema `allOf`, `anyOf`, `oneOf`, and `not` composition at object and property levels.
  - Local acyclic `$defs` resolution with explicit rejection of external, recursive, and sibling references.
  - Property `const` and JSON-type-aware `enum` comparison.
  - Tuple arrays with `prefixItems` and tail-item policies, plus `format` annotations with opt-in `assert_formats=True`.
  - `Schema.validate_flag` (`{"valid": true|false}`), opt-in `first_error=True` validation mode, batch validation (`iter_validate`, `validate_many`, `RowValidationResult`), and reusable `ValidatorRegistry` / `builtin_validators`.
  - Typed Python record bounds for temporal values, finite `Decimal`, and `bytes` lengths.
  - Constrained schema inference (`infer`, `infer_schema_with_constraints`), migration tooling (`migration`, `SchemaMigrator.versions`, `has_path`, `cast_field`), `contracts` with SLA error-rate checks (`DataContract.validate_batch`, `to_dict`), `compatibility` helpers (`is_backward_compatible`, `breaking_changes`, `format_compatibility_report`, `compatibility_to_dict`), and OpenAPI 3.1 import/export (`from_openapi_schema`, `to_openapi_schema`).
  - JSON Schema conformance helpers (`validate_json_schema`, `validate_json_schema_flag`).
- **Global reference datasets & localization:**
  - Offline CLDR 49 territory, language, currency, and alias snapshots (`datasets`, `list_territories`, `list_languages`, `list_currencies`, `resolve_cldr_alias`, `dataset_by_name`, `search_references`) with bundled `Unicode-3.0` notice and content digests.
  - Pinned IANA tzdb 2026f identifier/link index (`timezone`, `timezones`, `is_valid_timezone`, `canonical_timezone`, `list_timezones`, `timezone_links`, `timezone_groups`) with bundled public-domain notice.
  - BCP 47 locale validation/normalization (`parse_locale_tag`, `match_locale`, `is_valid_locale_tag`, `canonicalize_locale_tag`, `normalize_locale_tag`).
  - Opt-in streaming OurAirports CSV importer (`load_ourairports`, `filter_airports`, `airport_by_iata`, `airport_by_ident`, `summarize_airports`) with SHA-256 verification and provenance metadata.
  - Semantic integrity regression checks (`verify_reference_integrity`).
- **Interoperability, query & normalization:**
  - Streaming JSON, NDJSON, CSV, and TSV readers/writers with duplicate-key rejection, strict quoting, configurable `max_bytes` / `max_record_bytes` / `max_depth` limits, and atomic sibling-temp filesystem writes.
  - `iter_ndjson_with_meta`, `SourceRecord`, `count_ndjson_records`, unified format dispatch (`detect_format`, `read_records`, `write_records`), `formats` (TOML/XML/safe YAML), optional `adapters` (pandas/Polars/Arrow), `flatten`/`unflatten`, columnar conversion (`to_columns`, `from_columns`), and Markdown exports (`dataset_to_markdown`, `profile_to_markdown`, `contract_to_markdown`).
  - Bidirectional typed JSON conversion (`to_jsonable`, `from_jsonable`, `convert_record`, `is_jsonable`, `assert_json_safe`) and opt-in `coerce_record` / `coerce_stream`.
  - JSON Pointer helpers (`get_path`, `set_path`, `has_path`, `delete_path`), explicit `Predicate` filtering, stable sorting, projection, ordered grouping, and lazy pagination.
  - Opt-in Unicode text/key normalization (`normalize_text`, `normalize_keys`, `normalize_record_fields`), exact `normalize_decimal`, and explicit-timezone `normalize_date` / `normalize_datetime`.
- **Streaming pipelines, analytics & SQLite governance:**
  - Streaming modules: `profiling`, `aggregate` (`rollup_counts`, `pivot_counts`), `pipeline` (`take`, `skip`, `tap`, `drop`, `enumerate_rows`, `fill_na`, `sort_by`, `to_csv`), `joins` (`anti_join`, `semi_join`), `sampling` (`iter_every_nth`, `bernoulli_sample`, `head_and_tail`), `window` (`window_aggregate`, `session_window`), `partition` (`chunk_records`, `round_robin_partition`, `hash_partition`), `hashing` (`dataset_hash`), `cdc` (`compute_cdc_events`, `apply_cdc_to_sqlite`), `anomaly` (`detect_zscore_anomalies`, `detect_iqr_anomalies`, `filter_anomalies`), `quality` (`field_quality_scores`, `assert_quality`), `summary` (`numeric_summary`, `numeric_fields`, `pearson_correlation`, `compare_summaries`), `reconcile` (`reconcile_to_dict`), `distinct_values`, and `count_records`.
  - SQLite integration: `create_sqlite_table_from_schema`, `sqlite_transaction`, `table_exists`, `count_sqlite_rows`, `iter_sqlite_table`, `upsert_sqlite_table`, `query_sqlite_table`, `delete_sqlite_rows`, `drop_sqlite_table`, `write_sqlite_batches`, `upsert_sqlite_batches`, `validate_sqlite_foreign_keys`, and `index_parent_keys`.
  - Governance & resilience: `SnapshotStore` (`verify`, `diff_versions`, `latest_version`, `delete_version`), `AuditLog` (`filter_by`, `to_ndjson`), `build_provenance_manifest`, `format_manifest_diff`, `LineageGraph` dict/Mermaid export, `MetricsCollector`, `retry_with_backoff`, `TokenBucket`, `BoundedCache`, and `checksum` (`stream_sha256`, constant-time verification).
- **Security & CLI:**
  - Security helpers: `is_safe_http_url`, `validate_download_url`, SSRF credential/reserved-IP checks, `sanitize_filename`, `safe_join`, `strip_control_chars`, `sanitize_csv_records`, `pseudonymize_value`, `redact_secrets`, `mask_phone`, `SecretStr`, `require_env`, `get_env_int`, `get_env_float`, `get_env_bool`, and `type_guards`.
  - Zero-dependency CLI `python -m datavault.cli` with 8 commands: `infer`, `profile`, `summary`, `reconcile`, `validate`, `mask`, `convert` (CSV/TSV/NDJSON/JSON), and `hash`.
- **Packaging & metadata:**
  - Added `[project.urls]` (`Homepage`, `Repository`, `Issues`, `Changelog`) in `pyproject.toml`.

### Changed
- Set PyPI distribution name to `datavault-toolkit` (preserving the `DataVault` brand, `datavault` import namespace, and `python -m datavault.cli`) and isolated PyPI uploads via `dist-pypi/` so `SHA256SUMS.txt` is attached only to GitHub Releases.
- Updated package version to `0.2.0` and development-status classifier from `3 - Alpha` to `4 - Beta`.
- Deduplicated NDJSON line parsing into `_parse_ndjson_line` and precomputed CSV header column mappings once per stream.
- Closed leaked `sqlite3.Connection` handles across SQLite tests (0 `ResourceWarning`s), consolidated redundant test files while preserving explicit public API contract assertions, and raised overall branch coverage to 95%+.

### Fixed
- **`interchange` input safety & diagnostics:** Rejected boolean resource limits (`True`/`False`), wrapped invalid UTF-8/Unicode and malformed CSV/TSV headers in `DataFormatError`, caught `decimal.InvalidOperation` and rejected non-finite CSV `Decimal` cells (`NaN`, `Infinity`, `-Infinity`, `sNaN`), enforced `max_depth` and exact container types on `Field(list)`/`Field(dict)` cells (re-raising `DataFormatError` before broad `ValueError` catches), and preserved `column`/`field` diagnostics on JSON array validation errors.
- **`anomaly` & `window` boundary validation:** Rejected non-finite (`NaN`/`inf`) and boolean anomaly thresholds/factors and `session_window` gaps, and ignored non-finite floats in z-score/IQR calculations so they cannot corrupt statistics to `NaN`.
- **`airports` header parsing:** Wrapped `reader.fieldnames` in `try ... except csv.Error` so malformed quotes in OurAirports CSV header rows raise `DataFormatError`.

### Compatibility / Migration Notes
- **Stricter exception normalization:** Callers of `interchange` and `airports` readers that previously caught raw `UnicodeDecodeError`, `UnicodeEncodeError`, `csv.Error`, or `decimal.InvalidOperation` on malformed inputs now receive `DataFormatError` (a `ValueError` subclass) with source coordinates where available.
- **Invalid numeric/limit parameters:** Passing `bool` to `interchange` byte/depth limits, `NaN`/`inf`/`bool` to `detect_zscore_anomalies`/`detect_iqr_anomalies`/`session_window`, or non-finite `Decimal` strings in CSV schema columns now raises `ValueError` / `DataFormatError` instead of silently succeeding or producing `NaN`.
- **CSV `Field(list)` / `Field(dict)` cells:** Now enforce `max_depth` and require the exact target container type (`list` vs `dict`) rather than accepting either container.

## 0.1.0

- Add typed field and schema definitions for mapping records.
- Validate nested objects and typed arrays with aggregated JSON Pointer issues.
- Materialize deep-copied defaults without mutating input data.
