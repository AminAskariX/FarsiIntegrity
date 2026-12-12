# MySQL adapter / اتصال MySQL

Initial MySQL 8.4 adapter: Python 3.12, trusted Oracle MySQL client, trusted Rust CLI, protected explicit client option file (not committed). Use a dedicated SELECT-only account. For remote hosts configure TLS with ssl-mode=VERIFY_IDENTITY and a trusted CA. Never pass passwords in CLI arguments.

```sh
python scripts/mysql_adapter.py --mysql /usr/bin/mysql --defaults /path/to/private.cnf --schema shop discover
python scripts/mysql_adapter.py --mysql /usr/bin/mysql --defaults /path/to/private.cnf --schema shop audit --table customers --column name --binary target/debug/farsiintegrity
```

Discovery lists visible InnoDB base tables; names are opt-in. Audits one explicitly selected non-generated utf8mb4 VARCHAR/TEXT-family column. No views, nontransactional tables, system schemas, arbitrary SQL, or non-ASCII identifiers. Metadata and row scans occur in separate read-only transactions; use a trusted static schema without concurrent DDL. The client option file, server and binaries must be trusted. No source modification, no source values or raw client errors in reports. Nulls skipped. Results use scan ordinals, not stable row IDs; column 1 means the selected column. Limits: 1,000 scanned rows, 4,096 bytes per text, 50,000 findings, 1,024 tables; exceeding a limit rejects the result. Child output buffered, no measured memory guarantee. Exit 0 clean/discovery, 1 findings, 2 error. No MariaDB compatibility claim, no migration or credential storage. Real database fixture CI uses MySQL 8.4.

## فارسی

اتصال اولیه فقط‌خواندنی MySQL از طریق کلاینت رسمی و هسته Rust انجام می‌شود. حساب مستقل SELECT و فایل تنظیمات حفاظت‌شده تعیین کنید. برای اتصال راه دور TLS معتبر ضروری است. کشف جداول InnoDB و ممیزی یک ستون متنی utf8mb4 غیرتولیدی انجام می‌شود. فراداده و اسکن در تراکنش‌های جداگانه فقط‌خواندنی هستند؛ منبع باید ثابت و مورد اعتماد باشد. نام‌های غیر ASCII، view، جدول‌های غیرتراکنشی و مهاجرت پشتیبانی نمی‌شوند. سقف هزار رکورد و ۴۰۹۶ بایت متن اعمال می‌شود. مختصات ترتیبی اسکن شناسه پایدار نیستند. هیچ مقدار خام یا خطای خام در گزارش چاپ نمی‌شود.

طراحی و برنامه‌نویسی: م. امین عسکری | AminAskariX.ir

**PERSIAN ROOTS. DIGITAL FUTURE.**  
ریشه‌های ایرانی، آینده دیجیتال.

## Read-only normalization preview / پیش‌نمایش نرمال‌سازی

```sh
python scripts/mysql_adapter.py --mysql /usr/bin/mysql --defaults /path/to/private.cnf --schema shop preview --table customers --column name --digits preserve
```

Explicit digit policy: preserve, ascii or persian. The same conservative letter/digit mapping as the Rust core is implemented in the adapter for this counts-only preview. Reports scanned rows, non-null text rows, proposed changes and groups of distinct original strings that normalize to the same exact Unicode string. Existing exact duplicates alone do not count as collisions. No values, keys, SQL updates or approval tokens are returned. This is not a migration execution or a database collation/constraint simulation; source must be trusted and static, with the same limits and read-only transaction rules as audit. Exit 0 no changes, 1 changes/collisions, 2 invalid or incomplete operation. Never use this preview as authorization to update a source.

سیاست ارقام صریحاً تعیین می‌شود: حفظ، ASCII یا فارسی. پیش‌نمایش تعداد رکوردهای بررسی‌شده، متن‌های غیر NULL، تغییرات پیشنهادی و گروه‌های برخورد حاصل از نرمال‌سازی را بدون انتشار مقدار یا شناسه گزارش می‌کند. تکرار دقیق موجود به‌تنهایی برخورد نیست. این بررسی فقط‌خواندنی، محدود و مبتنی بر برابری دقیق رشته است؛ جایگزین بررسی collation، محدودیت‌های واقعی مقصد، شناسه پایدار، مجوز مهاجرت یا تراکنش نوشتنی نیست. خروج ۲ یعنی عملیات نامعتبر یا ناقص.
