# Changelog

- Studio bridge now enforces streaming subprocess output limits and redacts process errors; regression coverage added.
## Unreleased
- Bound aggregate Studio header receive time and add trickle-client regression.
- Bound Studio concurrency to four connection handlers; add slow-client regression.
- Bound total Studio request-body read time and close response connections.
- Cap serialized Studio HTTP responses and reject empty Transfer-Encoding headers.
- Initial Unicode audit library and read-only stdin CLI.
- Explicit digit policies, byte offsets and diagnostic codes.
- Initial CI matrix and bilingual guides.
- Bounded UTF-8 line ingestion (1 MiB), JSONL schema v1 and explicit partial-report semantics.
- Added boundary, privacy, invalid UTF-8 and multi-megabyte stream tests.

- Added strict bounded CSV ingestion and private field-coordinate JSONL diagnostics (unreleased).

- Added explicit positional CSV policies with private diagnostics.

- Added exact rial/toman validation and bounded Solar Hijri date policies.
- Added CLI integration coverage for money, dates, optional fields and private reports.

- Added aggregate CSV discovery and scale tests.
- Added bounded JSONL auditing with duplicate decoded-key rejection, private coordinates and regression tests.
- Included the complete Apache-2.0 license text from SPDX.

- Added bounded exact normalized candidate grouping for explicit CSV columns; coordinate-only results, no merging.

- Added cross-platform development archive pipeline, checksums, packaging tests and project banner.

- Added read-only discovery and text audit of standalone SQLite snapshots with private findings and integration tests.

- Fix SQLite column-count decoding (checked i64 to usize conversion); add private declared foreign-key graph, composite/self-reference coverage and docs.

- Add conservative read-only SQLite dependency preview with deterministic ordering and blocked descendants.

- Add bounded, aggregate SQLite foreign-key integrity checks and privacy regressions.

- Separate cyclic dependency groups, missing parents and downstream blocked tables in migration previews.

- Add bounded, isolated SQLite staging normalization rehearsal with collision counts and verified rollback checks.

- Commit CI-generated Cargo.lock verified identical across Linux, macOS and Windows archives; enforce locked tests and disable matrix fail-fast.

- Add local bilingual Vue/TypeScript Studio report viewer, strict bounded parser, dark/light themes, filters, pagination, unit/browser tests and independent CI.

- Fix Node strip-only TypeScript incompatibility; add Studio dependency plan and staging rehearsal summary views with parser/browser regressions.

- Add local candidate review workspace, bounded validation, paginated record coordinates and SHA-256-bound review-only decision export.

- Add bilingual positional CSV rule builder with strict CLI argument serialization and browser tests; prepare locked npm install and public lockfile transfer.

- Commit verified Studio npm lockfile and require npm ci; remove temporary public lock transfer step.

- Add bounded loopback-only Studio bridge for fixed read-only Rust text/CSV/JSONL audit commands with real binary integration and browser tests.

- Disable direct source selection on hosted Studio origins, require local bridge response marker, and suppress server exception logging.

- Connect CSV Rule Builder to explicit typed local audits; preflight bridge capability before source transmission and add integration/privacy regression tests.

- Add bounded exact composite CSV candidate matching (up to eight distinct columns), backward-compatible reports and Studio review support.

- Add restricted read-only XLSX worksheet discovery and Rust Unicode text audit adapter, privacy/limit tests and packaged documentation.

- Display validated XLSX findings in Studio with actual worksheet and sparse cell coordinates; reject mixed worksheet reports.

- Add bounded PostgreSQL text-column adapter with read-only transaction, restricted identifiers, redacted reports and real database CI fixture.

- Add restricted MySQL 8.4 InnoDB adapter and database fixture CI; share bounded Rust text-report conversion across SQL adapters.

- Preserve executable aliases for PostgreSQL client dispatch; exercise MySQL 8.4 client directly in its fixture container without installing conflicting host server packages.

- Preserve Unicode line separators in SQL JSONL framing and add independent real-Rust SQL audit contract regressions.

- Add opt-in named, read-only SQL column discovery for PostgreSQL and MySQL.

- Add offline anonymous SQL column metadata inspection to bilingual Studio, with strict parser and pagination regressions.

- Add strict local read-only SQL source profiles and include SQL column/profile guides in host packages.

- Add end-to-end SQL profile regression tests to both real database fixture workflows.

- Reject unknown SQL engines and invalid identifiers at the direct profile dispatcher boundary.

- Bound SQL client and Rust audit stdout during capture, enforce deadlines and include process-limit regression tests in CI.

- Integrate the local Python SDK with existing bounded process capture, strict report contracts and mandatory real CLI tests, including composite candidates.

- Integrate authenticated loopback HTTP API with bounded request/response sizes, aggregate header/body deadlines, four connection slots and mandatory real-engine tests.

- Integrate restricted MCP stdio preview with four read-only tools, bounded framing, handshake checks and mandatory real Rust composite integration tests.

- Authenticate Studio local audit requests with a per-launch session token and preflight; clear browser credential on close. Accept Windows-specific aborted socket closure in timeout regression tests.

- Add authenticated Studio SQL source manager for up to eight startup-configured profiles, explicit table/column discovery and read-only audits, with real database HTTP fixture coverage.

- Add portable browser-based Studio host bundles, loopback launcher, deterministic asset allowlist, checksum and extracted real-engine smoke tests on the host CI matrix.

- Add restricted full-copy SQLite constraint rehearsal, actual UNIQUE/CHECK/deferred-FK diagnostics, transaction rollback verification and source immutability tests.

- Display separate SQLite constraint rehearsal and verified rollback reports in Studio; use a bounded cold-start readiness deadline for extracted desktop smoke tests.

- Add measured synthetic release-engine workload checks and independent exact-input verification of host and portable archives before upload.

- Add strict RustSec and npm lockfile advisory audit workflow and bilingual security model; correct benchmark JSON string ordinal to match key/value traversal.

- Replace yanked Serde 1.0.229 family with verified non-yanked 1.0.228, retaining separate compatible syn major versions and strict security gates.

- Integrate the bounded 100 ms API admission wait, deterministic capacity/overload tests, Linux resource workload and prior measured evidence.

- Add official MCP Python SDK 1.29.0 stdio interoperability gate across Linux, Windows and macOS.

- Add restricted new-file SQLite normalization export after verified rehearsal and rollback, refusing existing destinations and normalization-induced collisions.

- Add explicit source/engine SHA-256-bound SQLite copy approval plan and receipt, exclusive output and real-engine migration regression tests.

- Add read-only exact-commit technical release readiness gate with three-host artifact and benchmark verification; no automatic publication.

- Independently verify approved SQLite copies against source schema, row identities, type-sensitive values and exact normalization; add mandatory end-to-end engine regression.

- Require independent candidate verification in both SQLite migration planning and application before publishing a new file.

- Add isolated native Tauri offline Studio preview and unsigned three-host installer build pipeline; no native shell, filesystem or network privileges.

- Add bounded in-process audit report core for native desktop integration, with exact CLI parity regression tests.

- Connect native Studio to a single bounded in-process Rust audit command; retain portable SQL and migration workflows.
