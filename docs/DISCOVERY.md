# CSV discovery / کشف ساختار CSV

`farsiintegrity discover-csv < data.csv`

Read-only, headerless CSV profiling. Outputs one JSONL object per column after the entire input validates: record count, empty count, digit-only count and leading-zero count. Persian and Arabic digits are recognized. No raw values or column names are emitted. Empty input produces no output. Ragged or malformed input fails with exit 2. Memory is bounded by the CSV parser limits plus counters per column. Counts are evidence, not inferred semantic types; never automatically convert identifiers to numbers. Aggregate counts may still be sensitive.

این فرمان فایل CSV بدون سرستون را فقط می‌خواند و پس از اعتبارسنجی کامل، برای هر ستون تعداد رکوردها، مقادیر خالی، مقادیر صرفاً رقمی و مقادیر رقمی دارای صفر ابتدایی را گزارش می‌کند. ارقام فارسی و عربی پشتیبانی می‌شوند. مقادیر اصلی منتشر نمی‌شوند. ورودی خالی خروجی ندارد و ورودی ناسازگار با کد ۲ رد می‌شود. شمارش‌ها صرفاً شواهد هستند و نوع معنایی داده را تعیین نمی‌کنند. گزارش تجمیعی نیز ممکن است حساس باشد.
