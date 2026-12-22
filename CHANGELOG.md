# Changelog

## Unreleased

- Add exact Decimal normalization and explicit date/timezone normalization policies.
- Add JSON Schema `flag` output through `Schema.validate_flag`.
- Add an opt-in first-error validation mode that halts nested validation at its first issue.
- Add reusable named validator registration with stable issue codes and JSON Pointer paths.
- Validate temporal and finite decimal bounds and binary value lengths on typed Python records.

- Preserve JSON Schema `format` annotations and add explicit opt-in assertions.
- Support JSON Schema 2020-12 tuple arrays with `prefixItems` and tail-item policies.
- Add semantic integrity regression checks for bundled CLDR and IANA reference snapshots.
- Add explicit, non-coercive date/time, decimal, base64 and UUID string assertions.
- Preserve typed JSON Schema size bounds and report nested schema compatibility changes.
- Resolve local acyclic JSON Schema `$defs` references and reject unsupported reference forms explicitly.
- Import/export JSON Schema property `const` constraints and compare enum values using JSON type semantics.
- Validate JSON Schema `allOf`, `anyOf`, `oneOf`, and `not` composition at object and property levels.
- Stream JSON arrays one record at a time, add TSV interchange, and bound JSON/NDJSON/CSV/TSV input size, record size, and nesting depth.
- Add copy-on-write JSON Pointer updates, ordered grouping, and an opt-in original-key sidecar for recursive Unicode key normalization.
- Add offline CLDR 49 territory, language, and currency lookups with bundled licensing and integrity metadata.
- Add JSON Pointer access, explicit in-memory predicates, stable sorting, projection, and lazy pagination.
- Add opt-in Unicode normalization and collision-safe recursive mapping key normalization.
- Add streaming NDJSON/CSV readers and JSON/NDJSON/CSV writers with schema checks and atomic path exports.
- Convert dataclasses, enums, UUIDs, date/time, finite decimals, and explicitly encoded bytes to interoperable JSON values.
- Reconstruct typed Python records from JSON-compatible values with strict conversion and JSON Pointer errors.
- Add a pinned IANA tzdb time-zone identifier index with canonical link resolution and license/provenance metadata.
- Add an opt-in streaming OurAirports CSV importer with file provenance, integrity and coordinate validation.

## 0.1.0

- Add typed field and schema definitions for mapping records.
- Validate nested objects and typed arrays with aggregated JSON Pointer issues.
- Materialize deep-copied defaults without mutating input data.

## Unreleased (DataVault Expansion)

- Added streaming processing modules: `profiling`, `aggregate`, `pipeline`, `joins`, `sampling`, `window`, `partition`, `hashing`, `cdc`, `anomaly`.
- Added schema & contract tooling: `infer`, `migration`, `contracts`, `compatibility.format_compatibility_report`, `env_config`.
- Added interoperability & security modules: `formats` (TOML/XML/safe YAML), `adapters` (optional pandas/Polars/Arrow), `db` (SQLite), `sanitize` (CSV formula guard), `type_guards`, `url_safety`, `rate_limit`, `retry`, `checksum`, `batch_write`, `lookup_cache`.
- Added `python -m datavault.cli` (`infer`, `profile`, `summary`, `reconcile`, `validate`, `mask`, `convert`).
- Added batch schema validation (`iter_validate`, `validate_many`, `RowValidationResult`), built-in reusable validators (`builtin_validators`), contract error-rate SLAs (`DataContract.validate_batch`), and compatibility helpers (`is_backward_compatible`, `breaking_changes`, `compatibility_to_dict`).
- Expanded global reference helpers (`list_territories`, `list_languages`, `list_currencies`, `resolve_cldr_alias`, `is_valid_timezone`, `canonical_timezone`, `list_timezones`, `parse_locale_tag`, `match_locale`).
- Added NDJSON line-number metadata (`iter_ndjson_with_meta`, `SourceRecord`), schema-guided `convert_record`, multi-format CLI `convert` (CSV/TSV/NDJSON/JSON), and Markdown exports (`dataset_to_markdown`, `profile_to_markdown`).
- Added statistical & quality analytics (`numeric_summary`, `top_k_values`, `detect_iqr_anomalies`, `pearson_correlation`, `compare_summaries`, `field_quality_scores`).
- Added streaming combinators and samplers (`Pipeline.take`/`skip`/`tap`, `window_aggregate`, `iter_every_nth`, `bernoulli_sample`, `chunk_records`, `round_robin_partition`).
- Expanded SQLite integration (`create_sqlite_table_from_schema`, `iter_sqlite_table`, `upsert_sqlite_table`, `query_sqlite_table`, `write_sqlite_batches`, `validate_sqlite_foreign_keys`, `apply_cdc_to_sqlite`).
- Hardened security helpers (`is_safe_http_url`, SSRF credential/reserved-IP checks, `sanitize_filename`, `safe_join`, `pseudonymize_value`, `redact_secrets`, `SecretStr`, `require_env`, `get_env_int`, `get_env_bool`).
- Hardened `interchange` reliability and input safety: rejected boolean resource limits, wrapped invalid UTF-8/Unicode and malformed CSV headers in `DataFormatError`, rejected invalid/non-finite CSV `Decimal` cells, enforced `max_depth` and exact container types on `Field(list)`/`Field(dict)` cells, preserved `column`/`field` diagnostics on JSON array errors, deduplicated NDJSON line parsing, and consolidated interchange tests.
- Hardened `anomaly`, `window`, and `airports` edge cases (rejected non-finite/boolean anomaly thresholds and session gaps, skipped non-finite floats in anomaly detection, wrapped malformed OurAirports CSV headers in `DataFormatError`), expanded branch coverage across `coerce`, `anomaly`, `sampling`, `partition`, `openapi`, `window`, `infer`, and `airports` to reach 95%+ overall coverage, and added `[project.urls]` metadata in `pyproject.toml`.
- Added constrained schema inference (`infer_schema_with_constraints`), migration path inspection (`SchemaMigrator.versions`, `has_path`, `cast_field`), `coerce_stream`, and OpenAPI 3.1 export (`to_openapi_schema`).
- Added airport filtering/lookup (`filter_airports`, `airport_by_iata`, `airport_by_ident`), reference search (`dataset_by_name`, `search_references`), timezone link/group helpers (`timezone_links`, `timezone_groups`), and locale canonicalization (`is_valid_locale_tag`, `canonicalize_locale_tag`).
- Added unified format dispatch (`detect_format`, `read_records`, `write_records`), streaming flatten/unflatten, zero-dependency columnar conversion (`to_columns`, `from_columns`), and JSON Pointer deletion (`has_path`, `delete_path`).
- Added rollup/pivot aggregations, `MetricsCollector` timing summaries, `reconcile_to_dict`, `value_distribution`, `anti_join`/`semi_join`, `distinct_values`/`count_records`, `LineageGraph` dict/Mermaid export, and `Pipeline.fill_na`/`sort_by`/`to_csv`.
- Added SQLite transaction/inspection helpers (`sqlite_transaction`, `table_exists`, `count_sqlite_rows`), `SnapshotStore.verify`/`diff_versions`, `build_provenance_manifest`, `AuditLog.filter_by`/`to_ndjson`, `retry_with_backoff`, `TokenBucket` controls, constant-time checksums, and `BoundedCache.stats`/`clear`.
- Added JSON Schema conformance helpers (`validate_json_schema`, `validate_json_schema_flag`), `assert_json_safe`, `dataset_hash`, `DataContract.to_dict`, `format_manifest_diff`, `SnapshotStore.latest_version`/`delete_version`, `verify_reference_integrity`, and `summarize_airports`.
- Added `count_ndjson_records`, `is_jsonable`, `normalize_record_fields`, CLI `hash`, `assert_quality`, `filter_anomalies`, `numeric_fields`, `contract_to_markdown`, `Pipeline.drop`/`enumerate_rows`, `session_window`, `hash_partition`, `head_and_tail`, `delete_sqlite_rows`/`drop_sqlite_table`, `upsert_sqlite_batches`, `index_parent_keys`, `compute_cdc_events`, `validate_download_url`, `strip_control_chars`, `sanitize_csv_records`, `mask_phone`, and `get_env_float`.
- Closed leaked `sqlite3.Connection` handles across SQLite tests, expanded branch/error-path coverage for `convert`, `retry`, `normalize`, and `paths`, and consolidated redundant test files while preserving explicit public API export assertions.
