# PostgreSQL adapter / اتصال PostgreSQL

Use Python 3.12, an explicitly trusted installed psql client and the compiled Rust CLI. This initial adapter connects directly via libpq environment configuration (PGHOST, PGPORT, PGDATABASE, PGUSER and a protected PGPASSFILE). Use an independently restricted SELECT-only account with verified TLS for remote hosts (PGSSLMODE=verify-full, trusted CA). Do not use a privileged role or pass secrets in command arguments. No arbitrary SQL is exposed by the CLI.

```sh
python scripts/postgres_adapter.py --psql /usr/bin/psql --schema public discover
python scripts/postgres_adapter.py --psql /usr/bin/psql --schema public discover --names
python scripts/postgres_adapter.py --psql /usr/bin/psql --schema public audit --table customers --column name --binary target/debug/farsiintegrity
```

Discovery lists ordinary tables with SELECT privilege, with optional names. Audit accepts one ordinary non-temporary table and a built-in text/varchar column; ASCII identifiers only, no views, foreign tables, arbitrary expressions or system schemas. Uses ONLY (does not include inherited/partition descendants), explicit read-only repeatable-read transaction, rollback, row security on, statement and connection timeouts. Source server, binaries and libpq configuration must be trusted; this is not a malicious database sandbox. Use a static trusted source without concurrent DDL. No database changes, no SQL shell, no source values or raw client errors in reports. Nulls skipped. Results use one-based scan ordinals, not stable keys; column=1 refers to the explicitly selected column, not its catalog position. Maximum 1,000 scanned rows, 4,096 bytes per text, 50,000 findings, 1,024 discovered tables; over-limit operations fail, not truncate. No measured memory guarantee; subprocess results are buffered. Exit 0 clean/discovery, 1 findings, 2 invalid/incomplete. No automatic migration or credential storage. CI uses PostgreSQL 16 synthetic fixtures.

## فارسی

اتصال اولیه فقط‌خواندنی PostgreSQL از طریق کلاینت psql و موتور Rust انجام می‌شود. حساب کاربری مستقل با دسترسی SELECT و فایل امن رمز عبور تعریف کنید؛ برای اتصال راه دور TLS معتبر ضروری است. کشف جدول‌های عادی و ممیزی یک ستون متنی صریح انجام می‌شود. تراکنش فقط‌خواندنی، بازگشت، کنترل زمان، محدودیت هزار رکورد و ۴۰۹۶ بایت متن اعمال می‌شود. مقادیر NULL نادیده گرفته می‌شوند. شماره رکورد ترتیبی اسکن است و شناسه پایدار نیست؛ شماره ستون ۱ به ستون منتخب اشاره دارد. نام‌های غیر ASCII، view، جدول خارجی، فرزندان پارتیشن و عملیات مهاجرت فعلاً پشتیبانی نمی‌شوند. هیچ مقدار خام، رمز یا خطای خام در گزارش چاپ نمی‌شود.

طراحی و برنامه‌نویسی: م. امین عسکری | AminAskariX.ir

**PERSIAN ROOTS. DIGITAL FUTURE.**  
ریشه‌های ایرانی، آینده دیجیتال.

## Read-only normalization preview / پیش‌نمایش نرمال‌سازی

```sh
python scripts/postgres_adapter.py --psql /usr/bin/psql --schema public preview --table customers --column name --digits preserve
```

Explicit digit policy: preserve, ascii or persian. The same conservative letter/digit mapping as the Rust core is implemented in the adapter for this counts-only preview. Reports scanned rows, non-null text rows, proposed changes and groups of distinct original strings that normalize to the same exact Unicode string. Existing exact duplicates alone do not count as collisions. No values, keys, SQL updates or approval tokens are returned. This is not a migration execution or a database collation/constraint simulation; source must be trusted and static, with the same limits and read-only transaction rules as audit. Exit 0 no changes, 1 changes/collisions, 2 invalid or incomplete operation. Never use this preview as authorization to update a source.

سیاست ارقام صریحاً تعیین می‌شود: حفظ، ASCII یا فارسی. پیش‌نمایش تعداد رکوردهای بررسی‌شده، متن‌های غیر NULL، تغییرات پیشنهادی و گروه‌های برخورد حاصل از نرمال‌سازی را بدون انتشار مقدار یا شناسه گزارش می‌کند. تکرار دقیق موجود به‌تنهایی برخورد نیست. این بررسی فقط‌خواندنی، محدود و مبتنی بر برابری دقیق رشته است؛ جایگزین بررسی collation، محدودیت‌های واقعی مقصد، شناسه پایدار، مجوز مهاجرت یا تراکنش نوشتنی نیست. خروج ۲ یعنی عملیات نامعتبر یا ناقص.
