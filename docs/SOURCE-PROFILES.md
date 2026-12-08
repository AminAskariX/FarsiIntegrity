# Local SQL source profiles / پروفایل محلی منابع SQL

A trusted operator can reuse a local JSON file with exactly these fields:

```json
{"version":1,"engine":"postgres","client":"/usr/bin/psql","schema":"public"}
```

For MySQL use engine mysql, the absolute client path and an additional absolute defaults path to a trusted protected client option file. PostgreSQL uses its existing libpq environment. Never put passwords in the profile or commit local profiles. The profile is trusted executable configuration, not a sandbox or an authentication mechanism.

```sh
python scripts/source_profile.py --profile local.json discover
python scripts/source_profile.py --profile local.json columns --table customers
python scripts/source_profile.py --profile local.json audit --table customers --column name --binary /absolute/path/farsiintegrity
```

Only these three operations are supported. Reports omit names and raw values; existing adapter limits and read-only restrictions apply. Exit 0: success, 1: audit findings, 2: rejected operation. No browser endpoint, profile persistence service, arbitrary SQL or migration.

## فارسی

پروفایل محلی برای استفاده مجدد از تنظیمات اتصال مورد اعتماد است. رمز عبور را داخل JSON یا مخزن قرار ندهید. مسیر کلاینت و فایل تنظیمات MySQL باید مطلق باشد. برای PostgreSQL از تنظیمات محیطی libpq استفاده کنید. سه فرمان بالا فقط کشف جدول، کشف ستون و ممیزی را انجام می‌دهند. خروجی پیش‌فرض فاقد نام و مقدار اصلی است. این ابزار هنوز به Studio متصل نیست و محیط ایزوله امنیتی محسوب نمی‌شود. محدودیت‌های آداپتورهای SQL همچنان برقرارند.

طراحی و برنامه‌نویسی: م. امین عسکری | AminAskariX.ir

## Integration coverage / پوشش آزمون یکپارچه
The database fixture workflows exercise profile loading, anonymous table/column discovery, real Rust auditing, and rejection of views, oversized values and unsupported operations. Results are tracked in Actions; test presence does not imply a passing run.

گردش‌کارهای پایگاه داده بارگذاری پروفایل، کشف ناشناس جدول و ستون، ممیزی واقعی Rust و رد نماها، مقادیر بزرگ و عملیات غیرمجاز را بررسی می‌کنند. نتیجه اجرا در Actions قابل مشاهده است.

Direct dispatcher calls also reject unknown engines and invalid table/column identifiers before invoking a client. / فراخوانی مستقیم نیز موتور ناشناخته و شناسه نامعتبر را پیش از اجرای کلاینت رد می‌کند.
