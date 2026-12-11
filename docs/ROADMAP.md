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
- [ ] Native Tauri installers and independent host installation tests.
- [x] Restricted full-copy SQLite constraint rehearsal implementation (CI required; unsupported side-effecting schemas rejected).
- [ ] Approved production migration, stable source identity, complete transactional application and rollback verification across engines.
- [ ] Broader database/Excel typed and scale coverage, stable source identities, migration planning across engines.
- [x] Synthetic release-engine benchmark and archive verification gates implemented (measured CI results pending).
- [x] Locked Rust/npm known-advisory audit workflow implemented (first results pending).
- [ ] Official MCP client compatibility, full security review and native dependency review, broader scale/memory benchmarks, toolchain/provenance checks.
- [ ] Exact-commit release gate, verified packages and stable release.

## فارسی
تیک‌ها نشان‌دهنده پیاده‌سازی دامنه مشخص‌اند، نه آمادگی کامل تولید. نتایج دقیق آزمون‌ها در گزارش پیشرفت ثبت می‌شوند. نسخه بومی دسکتاپ، مهاجرت عملیاتی، تکمیل پوشش منابع داده، ممیزی امنیتی و انتشار پایدار هنوز باقی مانده‌اند. هیچ ادغام خودکار رکورد یا تغییر منبع بدون سازوکار تأیید مجاز نیست.
