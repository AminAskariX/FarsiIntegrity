# Studio preview / پیش‌نمایش استودیو

The Vue 3 / TypeScript Studio is a local report viewer, not a backend or migration executor. Install Node 24, then from the repository root:

```sh
cd studio
npm ci
npm run build
npm run preview
```

Open the loopback URL printed by Vite. Generate a completed CLI JSONL findings report and record its exit code. Choose 0 (clean) or 1 (findings) before importing. Exit 2 reports are rejected; the app relies on the operator's truthful confirmation, not a signed completion receipt. Supported inputs: Unicode, typed CSV, JSONL string audits, SQLite text and aggregate FK findings. Dependency plan and staging simulation summaries are supported via the report type selector. Discovery and raw graph reports are not yet imported. Candidate groups are supported in the review workspace. Limits: 8 MiB, 50,000 finding rows. No uploads, telemetry, browser storage or external assets; source values are not accepted as report fields. The browser and local OS may still retain memory or filename history. Use the built preview, not the development server, with sensitive reports. Do not expose the server on a network.

The npm lockfile was recovered from successful CI 48103907008, checked against its SHA-256, package manifest and registry integrity metadata. CI now uses npm ci. Dependency vulnerability review and full reproducibility checks remain pending. UI tests cover import, RTL/LTR switching, clear, malformed reports and no external network requests. Desktop Tauri, source selection, CLI invocation, rule editor and source-bound approval remain pending.

## فارسی

استودیو فعلاً نمایشگر گزارش محلی است. Node 24 را نصب کرده و دستورات بالا را اجرا کنید. پس از ساخت، آدرس محلی نمایش داده‌شده را باز کنید. کد خروج واقعی ممیزی را تعیین و فایل JSONL را وارد کنید. کد ۲ نامعتبر است؛ صحت کد خروج به تأیید کاربر بستگی دارد. گزارش برنامه وابستگی و شبیه‌سازی محیط موقت با انتخاب نوع گزارش پشتیبانی می‌شوند. گزارش گروه‌های تطابق در محیط بررسی انسانی پشتیبانی می‌شود؛ کشف ساختار و گراف خام هنوز پشتیبانی نمی‌شوند. سقف فایل ۸ MiB و ۵۰ هزار ردیف است. رابط فارسی راست‌چین، انگلیسی چپ‌چین، تم روشن و تیره، آمار، فیلتر و صفحه‌بندی دارد. هیچ داده‌ای به سرور خارجی ارسال یا در حافظه دائمی مرورگر ذخیره نمی‌شود. نسخه دسکتاپ و اجرای مستقیم موتور هنوز باقی مانده است.

طراحی و برنامه‌نویسی: م. امین عسکری | AminAskariX.ir

**PERSIAN ROOTS. DIGITAL FUTURE.**  
ریشه‌های ایرانی، آینده دیجیتال.

## Summary reports / گزارش‌های خلاصه
Choose Dependency plan for output of `plan-sqlite` or Transaction rehearsal for `simulate-sqlite`. Each is a single JSON object (max 1 MiB); the viewer validates ordinals, partitions, counts and exit-code consistency. It cannot authenticate the file or execute changes. انتخاب نوع گزارش و کد خروج واقعی ضروری است؛ نمایش بازگشت تأییدشده به معنی تأیید مستقل مرورگر یا آمادگی مهاجرت نیست.

## Candidate review / بررسی انسانی
Import the output of `candidates-csv --column N` in Candidate review mode. Record ordinals are paginated; groups can be marked pending, confirmed or rejected after independently inspecting the original data. Download the local review manifest, which contains decision IDs and SHA-256 of the exact imported report bytes, not source values. This digest identifies a report but does not authenticate it or bind it to a source snapshot. It is not a signature, approval to execute, or merge instruction. Reload/clear discards unsaved decisions. The app does not open or modify original records.

گروه‌های تطابق را پس از بررسی مستقل داده اصلی تأیید، رد یا در انتظار قرار دهید. فایل تصمیم‌ها شامل شناسه گروه‌ها و SHA-256 گزارش ورودی است؛ به منبع اصلی متصل یا امضاشده نیست و مجوز ادغام یا تغییر داده محسوب نمی‌شود. پاک‌کردن نشست تصمیم‌های ذخیره‌نشده را حذف می‌کند.

## Rule builder / سازنده قوانین
The independent CSV rule builder produces the positional policy specification and a JSON array of CLI arguments. It accepts the existing Rust policy vocabulary only, supports required/optional flags and up to 100 columns in the interface (CLI maximum 1024). Copy the arguments into your own local workflow; no shell or process is invoked. سازنده قوانین، نوع داده و اجباری یا اختیاری بودن هر ستون را مشخص می‌کند و تنها آرگومان تولید می‌کند؛ فایل یا داده‌ای اجرا و تغییر داده نمی‌شود.
