# Portable Studio desktop bundle / بسته محلی دسکتاپ

This is a portable browser-based desktop distribution, not a native Tauri installer. Main-branch CI builds the host Rust binary and locked Vue Studio, packages them with the Python launcher, verifies SHA-256 and tests authenticated HTTP and a real Rust audit from the extracted archive on Linux, Windows and macOS. Packages are temporary development artifacts until release gates pass.

1. Choose the matching OS/architecture archive (farsiintegrity-desktop-OS-ARCH.zip) and its .sha256 sidecar from a successful exact-commit CI run.
2. Verify SHA-256 against the sidecar, then extract the trusted archive. Keep the directory structure. On Unix ensure the binary has execute permission (chmod +x farsiintegrity). Python 3.12+ and a local web browser must already be installed.
3. From the extracted root run:

```sh
python scripts/desktop.py
```

On Windows use py -3.12 if needed. The launcher binds to an available IPv4 loopback port, prints a newly generated token and opens the default browser. Enter the token in Direct local audit. Do not copy it into a URL or share terminal output. Use --no-browser to open the displayed address manually, and --profile /absolute/path/to/profile.json (up to eight) to opt into configured SQL sources. Stop with Ctrl+C. Offline report import and local text/CSV/JSONL audit work without external services; SQL audits use the selected database configuration. Never proxy this development bridge to a network.

## فارسی
بسته قابل حمل شامل موتور اجرایی Rust، نسخه ساخته‌شده رابط Studio، راه‌انداز پایتون و مستندات است. نصب Node یا Rust برای اجرای بسته لازم نیست؛ پایتون ۳٫۱۲ یا بالاتر و مرورگر محلی لازم است. فایل مناسب سیستم‌عامل را از CI موفق دریافت و SHA-256 را بررسی کنید. پس از استخراج، دستور بالا را اجرا کنید. توکن نشست از ترمینال به فرم محلی منتقل می‌شود. برای پایان Ctrl+C بزنید. این بسته پیش‌نمایش قابل حمل مرورگری است، نه نصب‌کننده بومی Tauri یا نسخه پایدار.

طراحی و برنامه‌نویسی: م. امین عسکری | AminAskariX.ir

**PERSIAN ROOTS. DIGITAL FUTURE.**  
ریشه‌های ایرانی، آینده دیجیتال.

## Native Tauri offline preview / پیش‌نمایش بومی آفلاین
The separate `studio/src-tauri` application embeds the existing built Studio, without a Python server or browser tab. It supports offline report import, rule composition, candidate review and bounded native text/CSV/typed CSV/JSONL audit. A single fixed read-only native IPC command accepts explicit UTF-8 content (64 KiB, 50,000 findings, 8 MiB report); no path, command, network or filesystem plugin, SQL profile or migration execution. The WebView restricts navigation to embedded origins, denies new windows and allows only local Tauri IPC in its CSP. File inputs are user-mediated by the WebView. Tauri 2.13.0 and tauri-build 2.8.0 are pinned, and the exact native Cargo.lock used in the three successful host builds is now committed. CI refuses an absent or changed lockfile. Native preview CI builds unsigned NSIS (Windows), DEB (Linux) and DMG (macOS) artifacts using the same resolved lockfile, not stable releases. All three unsigned installer formats have been built and their downloaded archive and installer checksums independently verified. Strict native RustSec is currently blocked by RUSTSEC-2026-0543 (unmaintained chrono); the full-lock warning has not been waived. Actual per-host dependency-tree evidence and a bounded installed Linux window smoke test are now required in native CI (new results pending). Windows/macOS independent installation, real WebView IPC tests and code signing/notarization remain. System WebView prerequisites apply. See https://v2.tauri.app/start/prerequisites/ and https://v2.tauri.app/distribute/.

نسخه بومی اولیه رابط فعلی را در پنجره سیستم‌عامل اجرا می‌کند و برای مشاهده گزارش‌های محلی به پایتون یا تب مرورگر نیاز ندارد. ممیزی مستقیم متن و CSV و JSONL از رابط ثابت Rust با سقف ۶۴ KiB انجام می‌شود؛ منابع SQL و مهاجرت همچنان از مسیر قابل حمل یا CLI اجرا می‌شوند. نصب‌کننده‌های آزمایشی هر سه سیستم‌عامل ساخته و هش فایل‌ها به‌صورت مستقل بررسی شده است. فایل قفل وابستگی‌ها در مخزن ثبت شده، اما هشدار نگه‌داری chrono در RustSec همچنان مانع انتشار است. آزمون اجرای بسته نصب‌شده لینوکس و ثبت گراف واقعی وابستگی هر میزبان به CI اضافه شده و نتایج جدید هنوز تأیید نشده‌اند. این بسته‌ها امضای دیجیتال ندارند و نسخه پایدار نیستند.
