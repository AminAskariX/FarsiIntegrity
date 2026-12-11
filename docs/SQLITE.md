
# SQLite snapshots / پایگاه داده SQLite

Use only a trusted, offline, consistent SQLite backup in rollback-journal mode, with no concurrent writer and no WAL, SHM or journal sidecar. Do not copy a live database file in isolation. Use SQLite's backup facility or your application's supported backup/export first; convert the copy to rollback mode if necessary. The adapter opens an existing file read-only, enables query-only and disables trusted schema. It does not repair or migrate the source. It is not a sandbox for malicious database files.

```sh
farsiintegrity discover-sqlite --db snapshot.db
farsiintegrity discover-sqlite --db snapshot.db --names
farsiintegrity audit-sqlite --db snapshot.db --table customers
```

Discovery lists ordinary main-schema tables, column counts, and optionally table names. Names may be sensitive. Views, virtual/shadow tables and internal sqlite_ tables are excluded. Audit checks TEXT storage-class values only; numbers, blobs and NULL are not checked. Coordinates are one-based scan and column ordinals; scan order is not a stable primary key. Do not use coordinates as migration targets. Raw values and raw SQLite errors are not emitted. Limits: 1,024 tables/columns, 100,000 rows per scan, 256 KiB text, SQLite length limit 1 MiB. Engine cache/schema overhead is additional; no measured memory guarantee. Exit 2 invalidates partial audit output. Unicode findings are review candidates, not automatic changes.

## فارسی

تنها از نسخه پشتیبان معتبر و بسته‌شده SQLite در حالت rollback و بدون فایل جانبی WAL/SHM/journal استفاده کنید. این ابزار پایگاه داده زنده را مهاجرت یا اصلاح نمی‌کند. کشف ساختار تعداد ستون‌های جدول‌های عادی و در صورت درخواست صریح نام آن‌ها را نشان می‌دهد. ممیزی فقط مقادیر TEXT را می‌خواند و مختصات ترتیبی یافته‌ها را گزارش می‌کند؛ این شماره‌ها شناسه پایدار رکورد نیستند. مقادیر اصلی و خطاهای خام پایگاه داده چاپ نمی‌شوند. سقف اسکن ۱۰۰ هزار رکورد، ۱۰۲۴ ستون/جدول و ۲۵۶ KiB متن است. اعتبارسنجی روابط، کلید خارجی و مهاجرت در این مرحله انجام نمی‌شود. گزارش ناقص با کد خروج ۲ معتبر نیست.

## Relationship graph / نمودار روابط

`farsiintegrity graph-sqlite --db snapshot.db` emits primary-key column counts and declared foreign-key edges (including composite keys and self-references), using the same sorted one-based table ordinals as discovery. Constraint IDs are SQLite's zero-based IDs local to the child table. A null parent means the declared target was not among the ordinary discovered tables. At most 16,384 foreign-key column parts are processed. No names or values are emitted. This command is metadata only; exit 0 indicates successful discovery, not valid foreign-key data. It does not check orphan rows, key uniqueness or migration order.

در فرمان `graph-sqlite` تعداد ستون‌های کلید اصلی و روابط اعلام‌شده با شماره ترتیبی جدول‌ها گزارش می‌شود. کلیدهای مرکب و ارجاع به خود پشتیبانی می‌شوند. والد null یعنی جدول مقصد در فهرست جدول‌های عادی کشف نشده است. نام و مقدار داده منتشر نمی‌شود. سقف ۱۶٬۳۸۴ جزء کلید خارجی است. این مرحله فقط تحلیل فراداده است و صحت رکوردها یا ترتیب مهاجرت را تضمین نمی‌کند.

## Dependency preview / پیش‌نمایش وابستگی

`farsiintegrity plan-sqlite --db snapshot.db` returns deterministic parent-first table ordinals and a blocked list. Missing parents, cycles, self-references and their dependents are conservatively blocked. Exit 1 means blocked tables; 0 means no metadata blockers, not migration readiness. No SQL changes, row validation or transaction execution. Never use this output alone to authorize a migration.

این فرمان ترتیب پیشنهادی جدول‌ها را بر اساس روابط اعلام‌شده نشان می‌دهد. چرخه‌ها، ارجاع به خود، والد ناموجود و وابستگان آن‌ها مسدود می‌شوند. خروج ۱ یعنی وجود مانع ساختاری؛ خروج صفر مجوز مهاجرت نیست. هیچ داده‌ای تغییر نمی‌کند.

## Foreign-key data checks / اعتبارسنجی رکوردهای مرتبط

`farsiintegrity check-fk-sqlite --db snapshot.db` runs SQLite's built-in foreign-key check over ordinary tables, grouping violations by child/parent ordinal and constraint ID. Composite and nullable keys follow SQLite semantics. No row IDs, table names or raw values are emitted. Global budgets: 100,000 rows and 100,000 violations. These limits are not execution-time limits; use trusted offline snapshots only. Missing or unsupported parents and SQLite errors produce exit 2 with no complete report. Exit 1 means violations; exit 0 means no violations reported, not full database integrity. No mutations or automatic repair.

فرمان جدید رکوردهای دارای کلید خارجی ناسازگار را با قواعد خود SQLite بررسی می‌کند. خروجی تعداد موارد ناسازگار به تفکیک رابطه است، بدون شناسه رکورد یا داده خام. سقف سراسری صد هزار رکورد و صد هزار مورد ناسازگار است؛ این سقف تضمین زمان اجرا نیست. خطا با کد ۲ و بدون گزارش کامل، ناسازگاری با کد ۱ و نبود یافته با کد ۰ گزارش می‌شود. هیچ داده‌ای اصلاح یا حذف نمی‌شود.

The dependency plan additionally reports `cycles` (strongly connected groups including self-references), `missing_parent` (direct unresolved dependencies) and `blocked_dependents` (other downstream blocked tables). A table can belong to a cycle and also have a missing parent. These are metadata-only findings; no SQL execution plan is produced.

در خروجی برنامه وابستگی، گروه‌های حلقوی واقعی، جدول‌های دارای والد ناموجود و جدول‌های مسدودشده به‌علت وابستگی غیرمستقیم جداگانه گزارش می‌شوند. ترتیب پیشنهادی فقط بر اساس فراداده است و اجرای مهاجرت نیست.

## Transaction rehearsal / شبیه‌سازی تراکنش

`farsiintegrity simulate-sqlite --db snapshot.db --table customers --column name --digits preserve`

Explicitly select one ordinary table and non-hidden column and digit policy (`preserve`, `ascii`, `persian`). Only TEXT values are loaded into an isolated SQLite in-memory staging table. Original and proposed text remain local; the command executes an actual UPDATE transaction on staging, checks every staged working value against the proposed value, rolls back, then verifies count and bytewise equality against originals. Report contains counts only. Distinct original strings that normalize to the same proposed string are counted as collision groups; existing exact duplicates alone do not count. Limits: 100,000 scanned rows, 256 KiB per text and 16 MiB combined original/proposed/working payload; SQLite/index/journal overhead is additional. Exit 1 indicates changes or collisions; 0 means no change; 2 means invalid input or failed rehearsal. It does NOT replicate source triggers, uniqueness, foreign keys, affinity or schema constraints. Never treat a successful staging rollback as authorization to change production data.

در این فرمان ستون و سیاست ارقام صریحاً تعیین می‌شوند. فقط داده‌های متنی در جدول موقت درون حافظه کپی می‌شوند. تراکنش واقعی تغییر، بررسی نتیجه، Rollback و مقایسه تمام مقادیر با اصل اجرا می‌شود؛ هیچ دستور تغییری روی منبع اجرا نمی‌شود. گزارش صرفاً تعداد تغییر و گروه برخورد نرمال‌سازی را دارد. سقف داده متنی سه نسخه در مجموع ۱۶ MiB و سقف رکورد صد هزار است. این آزمون، ساختار و محدودیت‌های واقعی پایگاه داده مقصد یا تریگرها را شبیه‌سازی نمی‌کند و مجوز مهاجرت عملیاتی نیست.

## Full-copy constraint rehearsal / شبیه‌سازی محدودیت‌ها روی کپی کامل

`farsiintegrity rehearse-sqlite --db snapshot.db --table customers --column name --digits ascii`

This separate, restricted rehearsal uses SQLite's backup API to copy a trusted offline database into memory (maximum 32 MiB database/page footprint). It keeps the actual schema, indexes, UNIQUE/CHECK constraints and foreign keys, checks baseline integrity and FK validity, then normalizes one explicitly selected ordinary column on a rowid table. It executes UPDATE OR ABORT inside a transaction, checks actual proposed text and deferred FK constraints, rolls back, verifies target row count and original text and rechecks copy integrity/FKs. Reports counts, `constraint_blocked` and `rollback_verified`, not source values. It rejects triggers, virtual/shadow tables, missing FK parents, cascading or other side-effecting ON UPDATE actions, WITHOUT ROWID target tables and fully shadowed rowid aliases. Global ordinary row limit 100,000, text limit 256 KiB, combined original/proposed payload 16 MiB, schema/relationship limits also apply. Extra memory overhead and no hard wall-clock guarantee. A blocked constraint is a successful diagnostic (exit 1), not permission to repair; 0 means no proposed change; 2 means invalid/unsupported source or failed verification. No COMMIT and no source writes. Rollback verification covers target row count/text and database integrity/FKs, not bytewise equality of the entire in-memory copy. This is not a production migration executor.

در فرمان جدید از کپی کامل مستقل در حافظه استفاده می‌شود تا محدودیت‌های واقعی UNIQUE، CHECK و کلید خارجی در تراکنش بررسی شوند. پس از بررسی مقادیر پیشنهادی و کلیدهای خارجی معوق، Rollback انجام و تعداد رکورد و متن اصلی ستون منتخب دوباره کنترل می‌شود. سقف کپی ۳۲ MiB است؛ تریگر، جدول مجازی، تغییر آبشاری و جدول هدف بدون rowid پشتیبانی نمی‌شوند. هیچ COMMIT، تغییر منبع یا مجوز مهاجرت عملیاتی وجود ندارد.

## New-file normalization export (restricted engine primitive)
`export-sqlite-copy --db snapshot.db --table customers --column name --digits ascii --output new.db` rehearses and rolls back first, then repeats the verified transaction on the independent in-memory copy, commits there, checks integrity and writes an exclusively created new file through SQLite backup. It never writes the source or overwrites an existing file. This restricted primitive additionally rejects primary-key target columns, generated columns in the target table, and normalization-induced text collisions even without a UNIQUE constraint. Existing limits apply. Use only a trusted static snapshot and private destination directory without concurrent modification. Successful export exits 0 and emits counts; failures exit 2, discard any incomplete output. No automatic replacement of production databases. The CLI primitive is not itself an approval workflow; the separate planned approval wrapper will bind the snapshot and engine digests to explicit approval.

Use the [explicit approval workflow](MIGRATION.md) rather than the low-level export command for reviewed normalization plans.
