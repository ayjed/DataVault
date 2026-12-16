# DataVault development backlog

DataVault is a structured-data library, not a bundled copy of every public dataset. Core APIs stay dependency-free. Large or independently licensed datasets are versioned artifacts and optional downloads. Each generated artifact must record its source URL, upstream version/revision, retrieval date, SHA-256, license identifier, and attribution. No source is added until redistribution terms and update behavior are documented.

## Data sources and redistribution policy

| Data | Initial source | License / provenance rule | Planned delivery |
|---|---|---|---|
| Territory, currency, language and locale reference metadata | Unicode CLDR stable releases | `Unicode-3.0`; include the upstream notice and pinned CLDR version. Do not describe CLDR identifiers as ISO certification. | Compact, generated package snapshot; refresh tool must pin a stable release and verify schema/counts. |
| Time-zone identifiers and links | IANA Time Zone Database | Upstream `LICENSE` places data/code in the public domain except named BSD-derived files. Import only data needed for lookup and preserve the notice. | Compact identifier/alias index first; rule database remains Python `zoneinfo`/OS supplied. |
| Airports and top-level regions | OurAirports daily CSV exports | Public domain, community-maintained and explicitly without accuracy warranty. Include attribution/source date; do not present as government-authoritative. | Separate opt-in download/cache; never include multi-megabyte daily-changing dumps in the core wheel. |
| Other registries (postal formats, calling codes, units, MIME types) | To be evaluated per source | Require an authoritative maintainer, explicit redistribution license, versioned snapshots, stable identifiers and change monitoring. No scraping from commercial or unclear-license sources. | Add only after license/provenance review. |

## P0 — reliable structured contracts

- [x] Typed fields, nested records and arrays, aggregated path-addressed errors, default materialization without input mutation.
- [x] Initial JSON Schema import/export subset with unsupported keywords rejected explicitly.
- [x] Resolve local acyclic JSON Schema `$defs` references; reject external, recursive, and validation-sibling references explicitly.
- [x] Preserve property-level JSON Schema `const` and compare `enum` values using JSON type semantics; reject unsupported root assertions.
- [ ] Align remaining JSON Schema conversion with the 2020-12 core and validation vocabularies: standard validation output. Track unsupported dialects and formats instead of silently accepting them.
- [x] Support 2020-12 tuple arrays with `prefixItems`, schema-constrained tails, forbidden trailing items, and round-trip export.
- [x] Provide typed date/time, decimal and binary constraints through explicit format handlers; avoid coercion during validation. Native schemas support temporal/decimal bounds, binary lengths, and non-coercive format assertions; JSON Schema format assertion remains opt-in.
- [x] Add reusable validator registration with deterministic error codes and JSON Pointer escaping; custom callables are explicitly rejected by JSON Schema export.
- [x] Provide deterministic aggregate validation by default and an opt-in first-error mode.
- [ ] Compare schema versions and report breaking changes (removed fields, tightened constraints, incompatible type/enum edits) separately from safe additions.
- [ ] Add JSON Schema conformance fixtures and property-based edge tests without making a third-party runtime dependency mandatory.

## P0 — interoperable import, export and conversion

- [x] Add JSON and NDJSON readers/writers with line-number plus JSON Pointer diagnostics, streaming iteration, UTF-8 handling, and clear duplicate-key policy.
- [x] Add schema-guided CSV/TSV import/export with explicit null, boolean, decimal, date, nested-value and header policies; handle quoted newlines and malformed rows.
- [x] Keep eager and iterator interfaces behaviorally consistent; never read an entire large file for a streaming API.
- [x] Add atomic path exports (temporary sibling, flush, replace), explicit encoding/newline controls, and no implicit network access.
- [x] Add canonical Python/JSON conversions for Decimal, date/time, UUID, Enum, dataclasses and TypedDict; errors must identify unsupported values.
- [ ] Offer optional adapters for pandas/Polars, Apache Arrow, and OpenAPI 3.1 behind extras so the core stays dependency-free.
- [ ] Evaluate XML, TOML and YAML adapters independently; YAML must use safe loaders and preserve scalar type boundaries.

## P1 — globally useful reference datasets

- [ ] Establish a versioned dataset manifest and a `datavault.references` API that can identify dataset version, source, license, count and update date without network calls.
- [ ] Bundle compact CLDR territory/currency/language identifiers and names with aliases; distinguish canonical codes, deprecated aliases and localized display names.
- [x] Validate snapshot uniqueness, canonical timezone link targets, stable keys, expected record counts and upstream release metadata in automated regression tests.
- [ ] Add locale-aware lookup without silently guessing locale fallback; expose deterministic fallback chains explicitly.
- [x] Add an IANA time-zone name/link index, and clearly delegate offset/DST computation to the platform `zoneinfo` database.
- [ ] Add optional OurAirports import for countries, regions and airports with provenance on every export, stable identifiers, and the non-authoritative-data warning.
- [ ] Add dataset update automation that creates a reviewable diff, never updates from a floating URL without recording the resolved version/hash.

## P1 — normalization and querying

- [x] Add opt-in string normalization profiles for Unicode NFC/NFKC, trimming, whitespace folding and case folding; report key collisions and retain originals when requested.
- [ ] Add identifier normalization for CLDR aliases and locale tags; never infer a country, currency or timezone from ambiguous free text.
- [ ] Add explicit numeric/date normalization with timezone and rounding policies; reject lossy conversions unless the caller opts in.
- [x] Add safe nested-path get/set and JSON Pointer helpers with missing-vs-null distinction.
- [x] Add pure record filtering, stable multi-key sorting, projection, grouping and pagination over iterables; push down to an adapter when one is available.
- [x] Add query predicates (`eq`, `in`, ranges, existence, prefix) with a small documented grammar and no `eval` or SQL-string interpolation.
- [ ] Add streaming joins/lookup indexes only when measurable use cases and memory behavior are documented.

## P1 — trust, performance and maintenance

- [x] Set resource limits for parser depth/record size where the underlying parser permits it; make limits explicit and configurable.
- [ ] Preserve source row/line and column metadata through validation, conversion and export diagnostics.
- [ ] Benchmark representative small and large workloads; optimize from recorded results, not synthetic claims.
- [ ] Verify determinism, locale independence where promised, Python 3.10–3.15 support, Windows/Linux behavior, strict typing, lint, build and package metadata.
- [ ] Add source-license checks and generated-file freshness checks to CI; keep third-party notices next to their datasets.
- [ ] Keep changelog entries user-focused, document compatibility promises, and make no release until explicitly requested.

## Delivery order and acceptance bar

1. Publish this backlog and project policy.
2. Harden the existing schema and JSON Schema contract with spec-directed regression fixtures.
3. Add query and normalization primitives that support both in-memory records and import pipelines.
4. Add streaming JSON/NDJSON/CSV import/export and conversion.
5. Add compact CLDR and IANA reference packages with pinned provenance and licenses.
6. Add OurAirports as an opt-in, independently versioned dataset only after its size, update and accuracy behavior is tested.
7. Implement optional ecosystem adapters after their contracts can reuse the core schema and conversion APIs.

Every batch must close a real user task, include focused tests and docs, and pass the relevant full validation boundary. Contributions are not split merely to increase their count.
