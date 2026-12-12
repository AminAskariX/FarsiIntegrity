# Studio preview / پیش‌نمایش استودیو

The Vue 3 / TypeScript Studio is a local report viewer, not a backend or migration executor. Install Node 24, then from the repository root:

```sh
cd studio
npm ci
npm run build
npm run preview
```

Open the loopback URL printed by Vite. Generate a completed CLI JSONL findings report and record its exit code. Choose 0 (clean) or 1 (findings) before importing. Exit 2 reports are rejected; the app relies on the operator's truthful confirmation, not a signed completion receipt. Supported inputs: Unicode, typed CSV, JSONL string audits, SQLite text and aggregate FK findings. Dependency plan and staging simulation summaries are supported via the report type selector. Discovery and raw graph reports are not yet imported. Candidate groups are supported in the review workspace. Limits: 8 MiB, 50,000 finding rows. No external uploads, telemetry, browser storage or external assets; source values are not accepted as report fields. The browser and local OS may still retain memory or filename history. Use the built preview, not the development server, with sensitive reports. Do not expose the server on a network.

The npm lockfile was recovered from successful CI 48103907008, checked against its SHA-256, package manifest and registry integrity metadata. CI now uses npm ci. Dependency vulnerability review and full reproducibility checks remain pending. UI tests cover import, RTL/LTR switching, clear, malformed reports and no external network requests. Desktop Tauri, database source selection and source-bound approval remain pending. A limited local CLI bridge and CSV argument builder are available.

## فارسی

استودیو فعلاً نمایشگر گزارش محلی است. Node 24 را نصب کرده و دستورات بالا را اجرا کنید. پس از ساخت، آدرس محلی نمایش داده‌شده را باز کنید. کد خروج واقعی ممیزی را تعیین و فایل JSONL را وارد کنید. کد ۲ نامعتبر است؛ صحت کد خروج به تأیید کاربر بستگی دارد. گزارش برنامه وابستگی و شبیه‌سازی محیط موقت با انتخاب نوع گزارش پشتیبانی می‌شوند. گزارش گروه‌های تطابق در محیط بررسی انسانی پشتیبانی می‌شود؛ کشف ساختار و گراف خام هنوز پشتیبانی نمی‌شوند. سقف فایل ۸ MiB و ۵۰ هزار ردیف است. رابط فارسی راست‌چین، انگلیسی چپ‌چین، تم روشن و تیره، آمار، فیلتر و صفحه‌بندی دارد. هیچ داده‌ای به سرور خارجی ارسال یا در حافظه دائمی مرورگر ذخیره نمی‌شود. نسخه دسکتاپ و اتصال مستقیم پایگاه داده هنوز باقی مانده است؛ ممیزی مستقیم فایل کوچک با پل محلی امکان‌پذیر است.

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

## Local Rust bridge / اتصال مستقیم محلی
From the repository root, build the trusted binary with `cargo build --locked` and the Studio with `cd studio && npm ci && npm run build`, then return to the root. Run `python scripts/studio_bridge.py --binary target/debug/farsiintegrity` (Windows: use the .exe path). Open http://127.0.0.1:4174. Choose Direct local audit, enter the session token printed in the terminal, select Text, CSV or JSONL and explicitly run a read-only audit. The file is sent to the loopback process only, not an external server. Maximum 64 KiB input, fixed command allowlist, no shell, no arbitrary path, 15-second child timeout, no raw error or request logging. No migration is exposed; optional SQL source inspection is described below. Host and Origin checks plus a custom header restrict browser cross-site requests; each audit additionally requires the per-launch session token. Use only a trusted binary and build directory. This is a development bridge, not a production server or Tauri package.

در ریشه پروژه هسته Rust و رابط را بسازید و پل پایتون را با مسیر فایل اجرایی معتبر راه‌اندازی کنید. فقط روی 127.0.0.1 گوش می‌دهد؛ ممیزی متن، CSV و JSONL تا ۶۴ KiB با انتخاب صریح کاربر انجام می‌شود. هیچ فرمان دلخواه، مسیر داده، عملیات مهاجرت یا خطای خام پذیرفته یا منتشر نمی‌شود. این پل برای استفاده محلی توسعه است و با توکن اختصاصی نشست احراز هویت می‌شود.

Direct source selection is disabled on non-loopback origins (including hosted Studio previews). The bridge response marker is a compatibility check; the separate session token authorizes audits. Only use a trusted local server.

انتخاب فایل برای ممیزی مستقیم در نسخه میزبانی‌شده غیرفعال است؛ نشانگر پاسخ پل، احراز هویت رمزنگاری‌شده نیست.

## Typed direct audit / ممیزی نوع‌دار مستقیم
Select policies in Rule Builder and choose Use policies in local audit. Review the active schema, select a headerless CSV and explicitly run the audit. Only the eight existing policy tokens and optional `?` suffix, maximum 100 columns, are accepted by the bridge. A read-only capability probe precedes source transmission; ordinary preview without the bridge does not receive a source POST. The authenticated session probe must succeed before source transmission. در سازنده قوانین، سیاست ستون‌ها را مشخص و به ممیزی محلی منتقل کنید. پس از بررسی طرح فعال و انتخاب فایل، ممیزی فقط‌خواندنی را اجرا کنید. قبل از ارسال فایل وجود پل محلی بررسی می‌شود؛ هیچ فرمان دلخواه یا تغییر داده اجرا نمی‌شود.

Composite candidate reports from `candidates-csv --columns 2,4` can also be imported; all matching columns are shown and preserved in the review manifest. گزارش تطابق ترکیبی نیز قابل بررسی است؛ ترتیب ستون‌ها در گزارش تصمیم حفظ می‌شود.

## Excel reports / گزارش اکسل
Import completed JSONL findings from `scripts/xlsx_adapter.py audit` under Audit findings mode. Studio validates worksheet and Excel row/column ranges, displays the worksheet number and actual coordinates, and rejects mixed worksheet or non-XLSX findings in the same report. Its existing 8 MiB and 50,000 finding limits still apply. The original workbook is not opened by Studio. گزارش تک‌کاربرگ اکسل پس از اجرای ممیزی وارد استودیو می‌شود؛ شماره کاربرگ و مختصات واقعی سلول نمایش داده می‌شوند. انتخاب مستقیم فایل Excel هنوز پشتیبانی نمی‌شود.

## Authenticated session / نشست احراز هویت‌شده
The bridge generates a random 256-bit token at launch (or accepts an explicitly configured strong FI_STUDIO_TOKEN for automation). Enter it in the password field; never place it in a URL or commit it. The authenticated `/api/session` probe succeeds before any file POST. The browser keeps it only in component memory; closing the audit section or clearing the workspace removes it. Restart the bridge to rotate the token. Only trusted local processes and build assets may be used; HTTP loopback and bearer tokens do not isolate privileged local processes. توکن تولیدشده هنگام اجرا را از ترمینال وارد کنید. پیش از ارسال فایل احراز هویت انجام می‌شود؛ بستن بخش یا پاک‌کردن نشست توکن را حذف می‌کند. با راه‌اندازی مجدد پل، توکن پیش‌فرض عوض می‌شود. سرویس را روی شبکه منتشر نکنید.

## Live SQL source manager / مدیریت منابع SQL
At startup, append `--profile /absolute/path/to/profile.json` (repeat up to eight times; see [source profiles](SOURCE-PROFILES.md)). Enter the session token, expand Local SQL sources, load configured sources, choose a profile, discover tables and columns, and explicitly run a read-only text audit. Named metadata is returned only after authenticated actions; profile paths, credentials and source values are not returned. Only the common ASCII identifier subset is selectable. The browser cannot supply a path, connection credentials or arbitrary SQL. PostgreSQL profiles use the bridge process's trusted libpq environment; different schemas are supported, but per-profile independent PostgreSQL credential environments are not. Existing SQL row/text limits and static trusted database requirements apply. The selected database may be remote; the bridge uses its configured SQL client to contact it. Reports use unstable scan ordinals, not row keys. No migration or writes. در راه‌اندازی پل حداکثر هشت پروفایل محلی مجاز معرفی کنید. با توکن نشست، منبع، جدول و ستون متنی قابل ممیزی را انتخاب کنید. مسیر فایل، رمز و مقادیر رکورد به مرورگر بازگردانده نمی‌شوند. اتصال به پایگاه راه دور تابع تنظیمات کلاینت محلی است. شماره رکورد شناسه پایدار نیست و هیچ تغییر داده‌ای انجام نمی‌شود.

## SQLite constraint rehearsal reports / گزارش محدودیت‌های SQLite
Import the JSON output of `rehearse-sqlite` using SQLite constraint rehearsal mode and its actual exit code. The viewer distinguishes a blocked change from a verified rollback on an independent copy. Neither the report nor its display authorizes any writes. گزارش کپی مستقل را با حالت شبیه‌سازی محدودیت‌ها وارد کنید؛ مانع محدودیت و صحت بازگشت جداگانه نمایش داده می‌شوند. اجرای مهاجرت از این گزارش ممکن نیست.

## SQL normalization preview / پیش‌نمایش نرمال‌سازی SQL
After selecting an auditable text column in Local SQL sources, explicitly choose Preserve, ASCII or Persian digits and select Preview normalization. The authenticated loopback bridge accepts only the configured profile ID, selected table/column and one of three digit policies. The result contains bounded aggregate scan, non-null text, proposed-change and exact-string collision counts. No source values, keys, arbitrary SQL or writes are exposed. A malformed or inconsistent summary is rejected; changing the selection or closing the session clears it. This preview does not model database collation, uniqueness constraints, stable row identities or migration approval. It is not available in the offline native desktop IPC.

در بخش منابع SQL محلی، پس از انتخاب ستون متنی، سیاست ارقام را تعیین و پیش‌نمایش نرمال‌سازی را اجرا کنید. تعداد رکوردهای اسکن‌شده، متن‌های غیر NULL، تغییرات پیشنهادی و گروه‌های برخورد نمایش داده می‌شود. هیچ داده خام، شناسه رکورد یا دستور SQL دلخواه از مرورگر پذیرفته یا بازگردانده نمی‌شود. گزارش ناسازگار رد و با تغییر انتخاب یا بستن نشست پاک می‌شود. این قابلیت فقط‌خواندنی است و محدودیت‌های واقعی پایگاه داده یا مجوز مهاجرت را شبیه‌سازی نمی‌کند؛ در IPC نسخه بومی آفلاین فعال نیست.
