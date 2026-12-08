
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
