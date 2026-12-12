# Roadmap / نقشه راه

Implementation milestones and release gates are separate; an initial implementation is not full production acceptance. Current capabilities and exact CI evidence are recorded in [PROGRESS.md](PROGRESS.md).

- [x] Conservative Persian Unicode engine, bounded streaming CSV/JSONL, typed rules.
- [x] Read-only SQLite snapshot discovery, dependency graph and foreign-key diagnostics.
- [x] Exact single/composite-column candidate reports and human review.
- [x] Restricted modern Jalali dates and exact rial/toman rules.
- [x] Initial XLSX text audit and read-only PostgreSQL/MySQL adapters.
- [x] Bilingual Studio, rule builder, Python SDK and bounded local HTTP/MCP previews.
- [x] Studio local session authentication; SQL source manager implementation (latest CI still required).
- [x] Portable browser-based desktop distribution implementation (latest extracted-bundle CI still required).
- [x] Restricted offline Tauri viewer, bounded Rust native audit IPC and unsigned native installer builds on Linux, Windows and macOS.
- [x] Committed native Cargo.lock and independently verified installer archives/checksums on all three hosts.
- [x] Implement native installed-package smoke gates for Linux, Windows and macOS; actual results still required.
- [ ] Resolve full-lock RustSec maintenance advisory, confirm release-feature host graphs, verify actual installation and WebView IPC, and review native signing/provenance.
- [x] Restricted full-copy SQLite constraint rehearsal implementation (CI required; unsupported side-effecting schemas rejected).
- [x] Restricted SHA-256-bound approval and new-file SQLite copy migration implemented (CI required; never replaces original).
- [ ] Production migration across engines, independent authorization, stable row identities and operational recovery.
- [ ] Broader database/Excel typed and scale coverage, stable source identities, migration planning across engines.
- [x] Synthetic release-engine benchmark and archive verification gates implemented (measured CI results pending).
- [x] Locked Rust/npm known-advisory audit workflow implemented (first results pending).
- [x] Official Python MCP SDK 1.29.0 interoperability, strict dependency scans and resource/admission regression confirmed at 73a51f2.
- [ ] Broader MCP compatibility, full security/native dependency review, database scale and toolchain/provenance checks.
- [x] Exact-commit read-only technical release readiness workflow implemented (execution required).
- [ ] Verified readiness receipt, remaining release acceptance and stable release.

## فارسی
تیک‌ها نشان‌دهنده پیاده‌سازی دامنه مشخص‌اند، نه آمادگی کامل تولید. نتایج دقیق آزمون‌ها در گزارش پیشرفت ثبت می‌شوند. نسخه بومی دسکتاپ، مهاجرت عملیاتی، تکمیل پوشش منابع داده، ممیزی امنیتی و انتشار پایدار هنوز باقی مانده‌اند. هیچ ادغام خودکار رکورد یا تغییر منبع بدون سازوکار تأیید مجاز نیست.
