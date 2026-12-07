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
