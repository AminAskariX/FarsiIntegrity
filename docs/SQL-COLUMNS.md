# SQL column discovery / کشف ستون‌های SQL

Use the existing adapter connection options followed by `columns --table customers`.
Add `--names` only when schema identifiers may be disclosed. Results contain physical
column ordinals and a boolean indicating supported text types. No cell values are read.
Empty output means no visible supported table metadata; it is not proof that a table is absent.
Audit still requires its own permission/type checks and explicit column name.
MySQL requires a trusted static schema without concurrent DDL.

پس از گزینه‌های اتصال آداپتور، فرمان `columns --table customers` را اجرا کنید.
نام ستون‌ها فقط با گزینهٔ `--names` نمایش داده می‌شود. خروجی شامل شمارهٔ ساختاری
ستون و قابلیت ممیزی متنی است؛ هیچ مقدار رکوردی خوانده نمی‌شود. خروجی خالی
لزوماً به معنای نبود جدول نیست. ممیزی همچنان نیازمند بررسی مستقل مجوز و نوع ستون است.
در MySQL تغییر همزمان ساختار پشتیبانی نمی‌شود.

## Studio / محیط گرافیکی
Import anonymous `columns` JSONL (without `--names`) using SQL column metadata mode and exit 0. Sparse physical ordinals are preserved; eligibility is displayed in pages of 25. Named reports and unknown fields are rejected. This is offline inspection, not a live database connection.

در Studio نوع گزارش ساختار ستون‌های SQL و کد خروج صفر را انتخاب کنید. گزارش بدون نام را وارد کنید؛ شماره‌های واقعی ستون و قابلیت ممیزی در صفحات ۲۵تایی نمایش داده می‌شوند. اتصال زنده یا اجرای ممیزی از این بخش انجام نمی‌شود.
