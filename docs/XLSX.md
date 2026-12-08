
# Excel XLSX adapter / اتصال اکسل

Python 3.12 standard-library adapter invoking the trusted Rust CLI, with no Excel installation or new third-party dependencies. Use trusted local, static, transitional OOXML .xlsx files with standard workbook/worksheet locations. Not a general spreadsheet engine.

```sh
python scripts/xlsx_adapter.py discover workbook.xlsx
python scripts/xlsx_adapter.py discover workbook.xlsx --names
python scripts/xlsx_adapter.py audit workbook.xlsx --sheet 1 --binary target/debug/farsiintegrity
```

On Windows use the .exe binary. The discovery ordinal is workbook order; names are opt-in. The audit reads one explicitly selected worksheet, inspects shared, inline and plain string cells with real Rust Unicode audit, and returns sheet, actual Excel row (record), numeric column, decoded UTF-8 byte_offset and rule code. Sparse coordinates and rich-text runs are preserved. Formulas and cached formula values are skipped; numbers, dates, styles, external references, macros, and legacy XLS are not evaluated. OOXML escape sequences are rejected rather than silently misdecoded. Nonstandard paths, unsupported encodings and malformed input are rejected. This is not a sandbox for hostile spreadsheets.

Bounds: 16 MiB archive, 32 MiB sum of declared uncompressed sizes, 8 MiB per XML part, 1,024 entries, 256 worksheets, 100,000 selected cells/shared strings, 16 MiB serialized selected text, 256 KiB serialized batch/record, 100,000 findings; additional XML/parser memory overhead applies. No extraction to disk, no DTD/entities or external fetches, no writes, no raw source values or engine errors in output. The entire result is collected before reporting. Exit 0 clean or discovery succeeded; 1 findings; 2 error, discard output. Child timeout 15 seconds per batch, not a global time guarantee. Numeric/typed validation and direct XLSX selection inside Studio are not yet supported. Import a completed JSONL findings report into Studio's audit findings mode; its existing 8 MiB / 50,000 finding limits apply.

## فارسی

اتصال فقط‌خواندنی Excel با پایتون استاندارد و موتور واقعی Rust. ابتدا کاربرگ‌ها را با فرمان discover شناسایی کنید، سپس شماره کاربرگ را با audit تعیین کنید. خروجی مختصات واقعی سطر و ستون، موقعیت بایتی متن و شناسه قانون است. نام کاربرگ فقط با گزینه صریح نمایش داده می‌شود. متن مشترک و متن چندبخشی پشتیبانی می‌شوند؛ فرمول‌ها و نتایج ذخیره‌شده آن‌ها، اعداد و تاریخ‌ها بررسی نمی‌شوند. فایل XLS قدیمی، مسیرهای غیرمعمول و برخی escapeهای OOXML پشتیبانی نمی‌شوند. محدودیت‌های بالا اعمال می‌شوند؛ هیچ استخراج روی دیسک یا تغییر منبع انجام نمی‌شود. این نسخه فقط ممیزی Unicode است، نه موتور کامل اکسل یا مهاجرت.

طراحی و برنامه‌نویسی: م. امین عسکری | AminAskariX.ir
