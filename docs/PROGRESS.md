# Progress — 2026-12-07
Base HEAD: 8e07aad13e4b18b84671eec07300df4cfe24aa46. Only README existed; no open PRs or CI runs.
Added dependency-free Rust normalization and audit library, stdin CLI, unit and integration tests, CI matrix and initial bilingual documentation. Tests authored, not executed in this session; CI verification pending. No production migration or release.
Next: verify CI, add bounded streaming and structured report schema, then typed CSV ingestion and license text. Current CLI line size is not bounded; use trusted small input only.

## Streaming iteration — 2026-12-07
Base HEAD: a814161c3124e9c5e23421ca878b7cea85c8b42a. No open PRs; main only. CI run https://github.com/AminAskariX/FarsiIntegrity/actions/runs/47854096834: Ubuntu and Windows cargo test passed; macOS cancelled without runner, overall failure. Added bounded line reader, JSONL output, report contract and boundary/privacy/large-stream tests. New tests authored; execution pending CI. Next: verify all platforms, add CSV parser with explicit field/record limits and license text. No release.

## CSV iteration — 2026-12-07
Base HEAD: 0517b427e073aa8059eacd3f53f7b5384db53176. Main only, no open PRs or releases. Prior CI passed: https://github.com/AminAskariX/FarsiIntegrity/actions/runs/47866623222. Added strict bounded CSV reader, CLI, coordinate-only reports, parser and CLI tests, bilingual contract. New tests authored; CI execution pending. Next: verify CI, add typed schema policies and full Apache-2.0 license. No release.

## Typed policy iteration — 2026-12-07
Base HEAD: 9a4df779a5726f144136bd08fe8ac29d2520e752. Main only, no open PRs. Prior CI passed: https://github.com/AminAskariX/FarsiIntegrity/actions/runs/47891640582. Added explicit typed CSV policies, CLI integration, unit/integration tests and bilingual contract. New tests not executed locally; CI pending. Next: verify CI, add full license and exact monetary/date validation. No release.

## Exact money iteration — 2026-12-07
Base HEAD: b053d86ac9160cbe34de2b49c776d74a05163ea8. Main only, no open PRs returned; no push workflow runs returned for base HEAD. Money implementation commit: 17780a7b5d6ba8a2fc0407d4a6630045ff187c26. Added explicit rial/toman policies, checked i128 conversion and boundary unit tests. Tests authored, not executed locally; CI pending. Next: verify CI, add Jalali validation, CLI integration tests and full license. No release.

## Calendar and integration iteration — 2026-12-08
Base HEAD: 43088754fe493bdd689f6ac7b6e5a4597fbc201c. Branch search returned main; no open PRs returned. Prior run 47922939938: Linux and Windows passed, macOS cancelled. Base HEAD push CI 47934854127 completed successfully (https://github.com/AminAskariX/FarsiIntegrity/actions/runs/47934854127). Added CLI integration tests for exact money and bounded Jalali policies in c29d300199987f3b2481e4ab98a07a8486d41c5c; updated bilingual schema contract and changelog. New tests not executed locally; CI pending. LICENSE missing. Next: verify new CI, add full Apache-2.0 text, bounded JSON ingestion and schema discovery. No stable release.

## CSV discovery iteration — 2026-12-08
Base HEAD: 210deca92589b7882fb030c055ecb4c3973b0308. Branch search returned main (pagination cursor present); open PR search returned none. Base push CI completed successfully: https://github.com/AminAskariX/FarsiIntegrity/actions/runs/47945006519. Added bounded aggregate CSV profiling in 278d41a4d41df1c6f8ae39464183c9c7bdc08c76, CLI privacy and malformed-input tests in a7303e6329ae5bf52389dff1d94fb0187b3eec06, bilingual contract in c37cd517ca39558b13d05322ba0e011b49ab8c88. New tests authored, not executed locally; CI pending. Profiling is headerless and does not infer semantic types. Next: verify CI, add full Apache-2.0 license, bounded JSON ingestion and scale tests. No stable release.

## Discovery scale iteration — 2026-12-08
Base HEAD: b996136757b28b6fbb4a755655f15b9a5701540e. Branch pagination completed: main only; no open PRs returned. Base push Rust CI #15 completed successfully: https://github.com/AminAskariX/FarsiIntegrity/actions/runs/47970294153. Added 100,000-record aggregate and malformed-stream privacy integration tests in 013a3dc1bdc027a9a16608ca07db04b0a52d2890. New tests authored, not executed locally; CI pending. This is a scale regression test, not a measured memory benchmark. LICENSE still absent (404). Next: full Apache-2.0 text, bounded JSON ingestion, verify new CI. No stable release.

## JSONL and licensing iteration — 2026-12-08
Base HEAD: c86de7a3973349b2150d0d064b42a05cf5c7fb6e. Main only; no open PRs or releases. Base CI succeeded: https://github.com/AminAskariX/FarsiIntegrity/actions/runs/48039207367. Added bounded JSONL record audit using serde/serde_json, duplicate decoded-key rejection, private ordinal diagnostics, unit and CLI regression tests including 100,000 clean records, bilingual guide and SPDX Apache-2.0 license. Rust/Cargo unavailable locally; tests authored, execution pending CI. Dependency lockfile/reproducible build and security review remain open. No stable release. Next: verify CI, add lockfile, read-only adapters and semantic schema profiling.

## Candidate matching iteration — 2026-12-08
Base HEAD: 268afbecbd460f333c3f5ad19789083a538847f8. JSONL CI was queued at the preceding verification: https://github.com/AminAskariX/FarsiIntegrity/actions/runs/48090587580. Implemented single-column exact normalized candidate grouping, explicit row/key-byte limits, deterministic private record coordinates, no automatic merge, tests for bounds and malformed input, bilingual documentation. No local Cargo runtime; new CI pending. Remaining: fuzzy/multi-column evidence, human approval UI, dependency analysis, data adapters, safe migration, release engineering. No stable release.

## Packaging iteration — 2026-12-08
Base HEAD: 6bcaf78d4fd4a0909486691fc6084dccc6eefe73. Main only, no open PRs or releases. Verified CI success for Ubuntu, Windows and macOS: https://github.com/AminAskariX/FarsiIntegrity/actions/runs/48090907824. Added main CI development binary archive and checksum pipeline, Python packaging tests, version CLI, release criteria, and original SVG hero. New CI not yet verified; no local Rust compiler. Lockfile is generated by CI but remains uncommitted; no stable release.

## SQLite iteration — 2026-12-08
Base HEAD: 910e0150e896c1688768626dd503a6f2f35e5316. Packaging CI queued: https://github.com/AminAskariX/FarsiIntegrity/actions/runs/48091416135. Added pinned bundled rusqlite adapter for trusted offline rollback-mode snapshots, ordinary table discovery, explicit names opt-in, read-only text scanning, limits, redacted errors, tests for unchanged source bytes, identifier quoting and sidecar rejection, bilingual guide and package inclusion. Tests authored, no local Cargo; CI pending. No foreign-key audit, live database support, dependency security review or stable release yet.

## SQLite CI repair and graph — 2026-12-08
Base HEAD: e5de02e6ee013b5d18ed0e0bee318ebf36b7e681. Main only, no open PRs/releases. CI run https://github.com/AminAskariX/FarsiIntegrity/actions/runs/48091850231 failed on Ubuntu with E0277 (`usize: FromSql`); Windows/macOS cancelled. Fixed by decoding i64 then checked conversion. Added declared PK counts and FK graph with bounded parts, ordinal-only output, composite/self-reference/missing-parent tests and source-byte checks. No local Cargo; new CI pending. No row-level FK integrity or migration yet. Next: verify CI, add row-level constraints, dry-run planning and lockfile. No stable release.

## Dependency preview — 2026-12-08
Base HEAD: da8f4b800864a8a4e6db8c397fb1613a4f445030. Main only, no open PRs or releases. Previous graph CI queued (48092497236); no new passing evidence. Added bounded deterministic parent-first metadata plan, conservative blocking for cycles/self-references/missing parents and descendants, invalid ordinal validation, unit-style and CLI source-byte regression tests, bilingual guide. This is not a migration executor or row-level validation. Tests pending CI. Next: verify CI, row-level FK checks, lockfile and security review. No stable release.

## Foreign-key integrity iteration — 2026-12-08
Base HEAD: 56ce86cbb99b8ce26f6d7d7e34f92adfffb95f10. Concurrent dependency-plan commit preserved. Main only, no open PRs or releases. Base CI 48092831940 and graph CI 48092497236 queued; last confirmed success 48090907824, SQLite failure 48091850231. Added read-only foreign-key check with global row/violation budgets, deterministic aggregate reports, composite/null key and unchanged-source tests. No local execution; new CI pending. Next: verify CI, distinguish cycle members from blocked dependents, migration simulation and dependency lockfile/security review. No stable release.

## Dependency diagnostics — 2026-12-08
Base HEAD: a2055fdc3dd1393b1b5afe07ce8fd9f7b05eeaa7. Added iterative bounded strongly connected group discovery over blocked nodes, direct missing-parent and downstream-block classifications, CLI fields, regression test and bilingual contract. Existing parent-first preview retained. No local execution; CI pending. No migration execution or release. Next: verify current CI, plan/rollback simulation on disposable copies, lockfile and package verification.

## Transaction rehearsal — 2026-12-08
Base HEAD: 6cf436eb57c373efdb33cc00617874f167dc1b35. Main only, no open PRs or releases. CI 48093078521 passed on all three platforms; three nonexpired development artifacts verified via API. Latest CI 48093198987: Linux/Windows success, macOS cancelled; no fully green latest result. Added explicit single-column staging-only normalization rehearsal with real SQLite transaction, collision count, per-value rollback verification, row/byte bounds, source-byte and privacy regression tests, bilingual guide. New tests not executed locally, CI pending. No source schema/constraint simulation or production migration. Next: verify current CI, lockfile, constrained full-copy simulation and Studio. No stable release.

## Lockfile and artifact verification — 2026-12-08
Base HEAD: 196cd046d0a0fd8137638ab598781374975b67e3. Downloaded three development artifacts from successful run 48093078521 (Linux 16182528112, macOS 16181714825, Windows 16181578426); independently verified each inner ZIP against its SHA-256 sidecar and ZIP CRC. All three Cargo.lock files identical (SHA-256 f3e0eda0bb280ae210109819168404563186dc155582e3215b332defbf6e0141; Git blob d3a81765df05cb318b2ff9f712f6e77ead4f758e). Committed exact CI-generated lockfile and enforced --locked tests with fail-fast disabled. Archive validation is not installation testing or security certification. Latest simulation CI not yet verified. Next: dependency audit, toolchain pinning, verified full-copy rehearsal and Studio. No stable release.

## Studio preview — 2026-12-08
Base HEAD: 15846e85900a63aa87adbd16e4839aa5c84b0a0d. Main only, no open PRs or releases. Simulation CI 48096958407 completed successfully; locked CI 48097401183 queued at inspection. Added Vue 3/TypeScript local report viewer with explicit completed exit-code confirmation, bounded strict allowlisted parser, RTL/LTR, themes, distribution and paginated filtering, parser and browser tests, independent Studio CI and bilingual instructions. No local UI execution; CI pending. npm lockfile not yet committed; report viewer only, no direct Rust/Tauri invocation, no rule editor or migration execution. Next: verify UI build/CI, pin npm lockfile, support typed summary formats and constrained Rust integration. No stable release.

## Studio summary views — 2026-12-08
Base HEAD: d49ce141d9655529892d0f01160e4d19b2bf2609. Main only, no open PRs/releases. Studio CI 48098340894 failed at npm test with ERR_UNSUPPORTED_TYPESCRIPT_SYNTAX (parameter property); replaced with explicit class field. Added strict bounded plan and simulation parsers, partition/count/exit consistency, separate local views, mobile layout and unit/browser regressions. Raw graph/candidate import, direct Rust integration, npm lockfile pending. New CI pending; no browser test success claimed. No stable release.
