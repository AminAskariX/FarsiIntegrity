<p align="center"><img src="docs/assets/hero.svg" alt="FarsiIntegrity — Persian data integrity and auditing" width="100%"></p>

# FarsiIntegrity
Persian data integrity, auditing and safe migration toolkit.

**Early development — not production-ready.** Local-first, read-only by default. No automatic merging of customer records.

[فارسی](docs/README.fa.md) · [Roadmap](docs/ROADMAP.md) · [Progress](docs/PROGRESS.md)

## Quick start
Install stable Rust and Cargo, clone this repository, then run:
```sh
cargo test
cargo run -- audit < input.txt
```
UTF-8 input; findings contain one-based line number, zero-based UTF-8 byte offset and rule ID. Exit 0: no findings; 1: findings; 2: execution error. No raw text in output. Controls can be legitimate; findings require review. The library offers explicit digit normalization policies and conservative Persian letter mapping. No source modifications.

فارسی‌اینته‌گریتی؛ ابزار متن‌باز تحلیل و کنترل صحت داده‌های فارسی و برنامه‌ریزی مهاجرت ایمن.

طراحی و برنامه‌نویسی: م. امین عسکری | AminAskariX.ir

## Streaming reports
`cargo run -- audit --jsonl < input.txt` emits one JSON object per finding, schema version 1. Each physical line is limited to 1 MiB including its newline; invalid UTF-8 or oversized lines return exit 2. Output may be partial on error: discard it if exit 2. No source text is emitted. See [report contract](docs/REPORTS.md).

### CSV audit
See [CSV audit contract](docs/CSV.md) for bounded, read-only CSV inspection.

### Typed CSV
See [explicit column policies](docs/SCHEMA.md).

### JSON Lines
`cargo run -- audit-jsonl < records.jsonl` checks decoded keys and string values, rejects duplicate keys, and emits private ordinal diagnostics. [JSONL guide](docs/JSONL.md). [CSV discovery](docs/DISCOVERY.md).

## License
[Apache-2.0](LICENSE).

### Duplicate candidates
`cargo run -- candidates-csv --column 2 < customers.csv` finds exact normalized candidates without exposing keys or merging records. [Candidate guide](docs/CANDIDATES.md).

## Development builds
[CI artifacts](https://github.com/AminAskariX/FarsiIntegrity/actions) · [Release engineering](docs/RELEASE.md). Temporary packages are not stable releases.

### SQLite snapshots
Read-only schema discovery and text audit for trusted offline SQLite backups. [SQLite guide](docs/SQLITE.md).

`graph-sqlite --db snapshot.db` reports declared primary/foreign-key structure without names or row values.

`check-fk-sqlite --db snapshot.db` reports aggregate foreign-key violations without row identifiers or values.

`simulate-sqlite --db snapshot.db --table customers --column name --digits preserve` rehearses normalization and verifies rollback on isolated in-memory staging only.

## FarsiIntegrity Studio
Local Vue 3 / TypeScript report viewer, bilingual RTL/LTR and dark/light themes. [Run the Studio preview](docs/STUDIO.md). Not a migration executor.

### Excel XLSX adapter
Bounded read-only worksheet discovery and text audit through the Rust CLI. [Excel guide](docs/XLSX.md).

### PostgreSQL adapter
Read-only table discovery and explicit text-column audit through trusted psql and Rust. [PostgreSQL guide](docs/POSTGRES.md).

### MySQL adapter
Read-only InnoDB discovery and explicit utf8mb4 text-column audit. [MySQL guide](docs/MYSQL.md).

### Python SDK
[Local read-only Python SDK](docs/SDK.md) for trusted CLI executables and typed audit results.

### Local HTTP API
[Authenticated read-only loopback API](docs/API_MCP.md).

### MCP stdio preview
[Read-only MCP tools](docs/API_MCP.md#mcp-stdio-compatibility-preview), targeting revision 2025-11-25.

### Portable desktop preview
[Run a host-specific portable Studio bundle](docs/DESKTOP.md) with Python 3.12+ and your local browser.
