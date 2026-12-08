
# Duplicate candidates / رکوردهای احتمالاً تکراری

`cargo run -- candidates-csv --column 2 < customers.csv`

Use an explicit one-based column number in a headerless UTF-8 CSV. The command groups equal keys after the existing conservative Persian letter mapping and ASCII digit normalization. Leading zeros, case, punctuation, nonblank whitespace and half-spaces remain unchanged. Empty and whitespace-only values are excluded. This is single-column exact candidate matching, not identity verification, fuzzy matching or automatic deduplication.

Example synthetic input:

```csv
A,۰۰۱
B,001
C,1
```

Report: `{"schema_version":1,"column":2,"group":1,"records":[1,2]}`

Only record coordinates are emitted, ordered by first occurrence. Source values and normalized keys are never printed. Coordinates may still be sensitive. The entire input must pass validation before any group is emitted. Limits: 100,000 logical records; 16 MiB aggregate distinct normalized key bytes, plus bounded record/index/map overhead. No spill-to-disk or measured RAM claim. Exit 0: no candidates; 1: candidate groups; 2: invalid input, limits or I/O error (discard incomplete output).

## فارسی

ستون مورد نظر را با شماره از یک و در CSV بدون سرستون مشخص کنید. تطابق فقط بر اساس برابری پس از تبدیل حروف عربی مشخص و ارقام است. صفر ابتدایی، نیم‌فاصله، فاصله‌های غیرخالی و علائم حفظ می‌شوند. مقادیر خالی و صرفاً فاصله کنار گذاشته می‌شوند. خروجی فقط مختصات رکوردهای مشکوک را دارد؛ هیچ ادغام یا تغییر اطلاعاتی انجام نمی‌شود.

حداکثر ۱۰۰ هزار رکورد و ۱۶ MiB مجموع بایت کلیدهای نرمال‌شده متمایز، به‌علاوه سربار محدود حافظه. قبل از صدور گزارش کل ورودی اعتبارسنجی می‌شود. تطابق دقیق چندستونه و بررسی انسانی در Studio نیز در دسترس است؛ تشخیص فازی، تأیید وابسته به منبع و مهاجرت عملیاتی هنوز باقی مانده‌اند.

## Composite keys / کلید ترکیبی

`cargo run -- candidates-csv --columns 2,4 < customers.csv`

Select 1–8 distinct column ordinals. All selected components must be nonblank and exactly equal after conservative normalization. Tuple boundaries are preserved (no delimiter concatenation), and leading zeros remain significant. The JSONL contract uses `columns` instead of `column`; Studio accepts both but rejects mixed report formats. Existing `--column` output is unchanged. The same row and normalized-key payload budgets apply, with additional bounded tuple overhead. Candidate groups are hypotheses, never identity proof or authorization to merge.

یک تا هشت ستون متمایز انتخاب کنید. تمام اجزای کلید باید غیرخالی و پس از نرمال‌سازی برابر باشند. مرز ستون‌ها و صفرهای ابتدایی حفظ می‌شوند. خروجی چندستونه از فیلد `columns` استفاده می‌کند و Studio آن را برای بررسی انسانی می‌پذیرد. خروجی قبلی تک‌ستونه بدون تغییر است. هیچ ادغام خودکاری انجام نمی‌شود.
