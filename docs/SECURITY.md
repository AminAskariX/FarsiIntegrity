
# Security model / مدل امنیتی

FarsiIntegrity is a local-first, read-only audit and rehearsal tool. Use trusted executable files, built Studio assets, local profiles, and offline static SQLite snapshots. SQL adapters require a dedicated SELECT-only account and verified TLS for remote sources. Source values may exist in local process memory and database client transport; findings omit raw source values. Never expose the local Studio or API through a reverse proxy or shared network. MCP hosts can retain or transmit input; authorize each source explicitly. Do not treat a candidate group, review manifest, or rehearsal as permission to change production data.

## Dependency and release checks

The Security dependency audit workflow audits Cargo.lock with a pinned cargo-audit 0.23.0 and denies advisory warnings; it audits the locked npm graph including development dependencies at moderate-or-higher severity. No automated fixes, ignored advisory IDs or continue-on-error settings are used. The jobs preserve JSON reports even when an audit fails. Advisory database freshness and availability affect the result. A successful scan is not proof of no vulnerabilities: it is a point-in-time known-advisory check, not a penetration test, audit of bundled SQLite C source, or full supply-chain attestation.

References: [RustSec](https://rustsec.org/), [cargo-audit](https://docs.rs/crate/cargo-audit/0.23.0), [npm audit](https://docs.npmjs.com/cli/audit.html/).

Report suspected vulnerabilities privately through GitHub's private vulnerability reporting if enabled; otherwise contact the maintainer via AminAskariX.ir without including credentials, customer records or public exploit details. No security response-time guarantee is implied.

## فارسی
ابزار برای ممیزی و شبیه‌سازی فقط‌خواندنی محلی طراحی شده است. فایل اجرایی، رابط ساخته‌شده، پروفایل‌ها و نسخه‌های پشتیبان باید مورد اعتماد باشند. اتصال راه دور SQL نیازمند حساب SELECT و TLS معتبر است. سرویس محلی را به شبکه منتشر نکنید. داده ورودی ممکن است در حافظه فرایند یا میزبان MCP باقی بماند. گزارش و تصمیم بررسی انسانی مجوز تغییر پایگاه داده نیستند.

گردش‌کار امنیتی، وابستگی‌های قفل‌شده Rust را با نسخه مشخص cargo-audit و وابستگی‌های npm را از سطح moderate به بالا بررسی می‌کند. نتیجه JSON حتی هنگام شکست نگهداری می‌شود. هیچ اصلاح خودکار یا نادیده‌گیری هشدار انجام نمی‌شود. نتیجه موفق صرفاً بررسی آسیب‌پذیری‌های شناخته‌شده در زمان اجراست و جایگزین ممیزی کامل امنیتی نیست.

طراحی و برنامه‌نویسی: م. امین عسکری | AminAskariX.ir

**PERSIAN ROOTS. DIGITAL FUTURE.**  
ریشه‌های ایرانی، آینده دیجیتال.
