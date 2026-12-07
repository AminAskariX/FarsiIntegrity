# Typed CSV policies / قوانین نوع‌دار
Use headerless UTF-8 CSV: `cargo run -- audit-csv --schema id,decimal?,mobile < data.csv`.
Policies are positional, required by default; suffix ? permits an empty field. Types: text, id (digits only), integer (optional minus), decimal (optional minus, ASCII dot, no grouping), mobile (Iranian domestic 09 plus nine digits). Persian and Arabic digits are accepted; no trimming, numeric conversion, rounding or source changes. Decimal is lexical only, not a financial amount or currency validation. Mobile is a format check, not ownership or allocation verification. Header rows are not skipped. Width mismatch returns 2; findings return 1; clean input returns 0. Typed findings use byte_offset 0 to indicate the entire field. Reports never include field values. Discard partial output on exit 2.

## فارسی
برای CSV بدون سرستون، قوانین را به ترتیب ستون‌ها تعیین کنید. علامت ? مقدار خالی را مجاز می‌کند. انواع: متن، شناسه رقمی، عدد صحیح، اعشاری و قالب داخلی موبایل ایران. ارقام فارسی و عربی پذیرفته می‌شوند؛ صفر ابتدایی حفظ می‌شود. هیچ داده‌ای تغییر نمی‌کند. اعشار فقط از نظر قالب بررسی می‌شود و اعتبار مالی یا واحد پول را تضمین نمی‌کند. شماره موبایل فقط از نظر قالب بررسی می‌شود. گزارش شامل مقدار اصلی نیست. در خطای اجرا (۲) گزارش ناقص را کنار بگذارید.

## Exact money / مبلغ دقیق
`rial` and `toman` are explicit column policies; `?` permits empty values. Signed amounts and Persian/Arabic digits are supported. Conversion uses checked i128 whole rials; no rounding, grouping separators or currency inference. One toman equals ten rials; fractional tomans are accepted only when exactly representable in whole rials. This is validation, not accounting reconciliation.

سیاست‌های `rial` و `toman` واحد پول را صریح تعیین می‌کنند. تبدیل دقیق به ریال صحیح، بدون گرد کردن یا حدس واحد انجام می‌شود. اعشار تومان فقط در صورت تبدیل دقیق به ریال پذیرفته می‌شود. سرریز و مقادیر نامعتبر با `schema.money` گزارش می‌شوند؛ مقدار اصلی افشا نمی‌شود.

## Solar Hijri / تاریخ شمسی
The `jalali` policy accepts YYYY-MM-DD with ASCII, Persian or Arabic digits and ASCII hyphens, years 1390–1410 inclusive. It uses an explicit leap-year table; no extrapolation, calendar conversion or timezone inference. Optional `jalali?` permits empty fields. Invalid dates and unsupported years produce `schema.jalali` without the original value.

قانون `jalali` تاریخ شمسی را در بازه ۱۳۹۰ تا ۱۴۱۰ با قالب سال-ماه-روز و خط تیره انگلیسی بررسی می‌کند. سال‌های کبیسه از جدول محدود تعیین می‌شوند؛ تبدیل تقویم یا منطقه زمانی انجام نمی‌شود. علامت ? مقدار خالی را مجاز می‌کند. تاریخ نامعتبر یا خارج از بازه با کد خطا و بدون افشای مقدار گزارش می‌شود.
