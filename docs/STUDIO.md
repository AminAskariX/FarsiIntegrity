# Studio preview / پیش‌نمایش استودیو

The Vue 3 / TypeScript Studio is a local report viewer, not a backend or migration executor. Install Node 24, then from the repository root:

```sh
cd studio
npm install
npm run build
npm run preview
```

Open the loopback URL printed by Vite. Generate a completed CLI JSONL findings report and record its exit code. Choose 0 (clean) or 1 (findings) before importing. Exit 2 reports are rejected; the app relies on the operator's truthful confirmation, not a signed completion receipt. Supported inputs: Unicode, typed CSV, JSONL string audits, SQLite text and aggregate FK findings. Dependency plan and staging simulation summaries are supported via the report type selector. Discovery, candidate groups and raw graph reports are not yet imported. Limits: 8 MiB, 50,000 finding rows. No uploads, telemetry, browser storage or external assets; source values are not accepted as report fields. The browser and local OS may still retain memory or filename history. Use the built preview, not the development server, with sensitive reports. Do not expose the server on a network.

Development dependencies currently use compatible version ranges; the npm lockfile will be captured from CI and reviewed before a reproducible release. UI tests cover import, RTL/LTR switching, clear, malformed reports and no external network requests. Desktop Tauri, source selection, CLI invocation, rule editor and human approval remain pending.

## فارسی

استودیو فعلاً نمایشگر گزارش محلی است. Node 24 را نصب کرده و دستورات بالا را اجرا کنید. پس از ساخت، آدرس محلی نمایش داده‌شده را باز کنید. کد خروج واقعی ممیزی را تعیین و فایل JSONL را وارد کنید. کد ۲ نامعتبر است؛ صحت کد خروج به تأیید کاربر بستگی دارد. گزارش برنامه وابستگی و شبیه‌سازی محیط موقت با انتخاب نوع گزارش پشتیبانی می‌شوند. گزارش کشف ساختار، گروه‌های تطابق و گراف خام هنوز پشتیبانی نمی‌شوند. سقف فایل ۸ MiB و ۵۰ هزار ردیف است. رابط فارسی راست‌چین، انگلیسی چپ‌چین، تم روشن و تیره، آمار، فیلتر و صفحه‌بندی دارد. هیچ داده‌ای به سرور خارجی ارسال یا در حافظه دائمی مرورگر ذخیره نمی‌شود. نسخه دسکتاپ و اجرای مستقیم موتور هنوز باقی مانده است.

طراحی و برنامه‌نویسی: م. امین عسکری | AminAskariX.ir

**PERSIAN ROOTS. DIGITAL FUTURE.**  
ریشه‌های ایرانی، آینده دیجیتال.

## Summary reports / گزارش‌های خلاصه
Choose Dependency plan for output of `plan-sqlite` or Transaction rehearsal for `simulate-sqlite`. Each is a single JSON object (max 1 MiB); the viewer validates ordinals, partitions, counts and exit-code consistency. It cannot authenticate the file or execute changes. انتخاب نوع گزارش و کد خروج واقعی ضروری است؛ نمایش بازگشت تأییدشده به معنی تأیید مستقل مرورگر یا آمادگی مهاجرت نیست.
