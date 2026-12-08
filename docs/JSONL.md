# JSON Lines audit / ممیزی JSONL

Run: `cargo run -- audit-jsonl < records.jsonl`.

Each physical line must contain one complete UTF-8 JSON value (objects, arrays, scalars accepted). Blank lines, duplicate decoded object keys, invalid UTF-8, trailing values and unsupported numeric range/nesting return exit 2. Maximum line size is 1 MiB including the newline. A final line without newline is supported. Input is never written. Only one record is parsed at a time; per-record memory includes parser state, keys and findings. This is not a measured memory benchmark.

Both object keys and string values are inspected in encounter order. Findings contain schema_version, record (one-based physical line), string_index (one-based ordinal of decoded keys and string values within the record), kind (key/value), byte_offset (zero-based UTF-8 offset in the decoded string) and code. Neither keys nor values appear in diagnostics. Parser error details are redacted. Numeric values are not interpreted financially or normalized. Ordinary JSON arrays spanning lines, schema inference and database adapters are outside this command's scope.

Exit 0 = no findings; 1 = findings; 2 = invalid input or I/O error. Discard partial reports on exit 2. No findings from a malformed record are emitted, but prior valid records may already have produced output.

## فارسی

هر سطر فیزیکی باید یک مقدار کامل JSON با کدگذاری UTF-8 داشته باشد. کلید تکراری پس از رمزگشایی، سطر خالی، ساختار نامعتبر و داده خارج از محدودیت عمق یا دامنه عددی با کد ۲ رد می‌شود. سقف هر سطر با احتساب پایان سطر یک MiB است. ورودی فقط‌خواندنی است و حافظه به یک رکورد و ساختارهای کمکی آن محدود می‌شود.

کلیدها و مقادیر رشته‌ای به ترتیب مشاهده بررسی می‌شوند؛ گزارش فقط شماره رکورد و شماره ترتیبی رشته، نوع کلید/مقدار، موقعیت بایتی متن رمزگشایی‌شده و شناسه قانون را دارد. مقدار یا نام کلید اصلی و متن خطای خام منتشر نمی‌شود. اعداد از نظر مالی تحلیل نمی‌شوند. در خطای کد ۲ گزارش ناقص را کنار بگذارید. این قابلیت هنوز جایگزین ممیزی کامل معنایی یا مهاجرت داده نیست.
