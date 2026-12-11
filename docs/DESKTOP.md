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
