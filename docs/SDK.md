# Python SDK / رابط برنامه‌نویسی پایتون

The local SDK wraps a trusted compiled Rust CLI using the existing bounded process helper. No external dependencies, arbitrary command execution, automatic merging, network access or source writes. Python 3.12+. Add the repository's scripts directory (or the packaged scripts directory) to your Python import path.

```python
from fi_sdk import Client, AuditError

client = Client("target/debug/farsiintegrity")
result = client.audit_csv("علي,1.25\n".encode("utf-8"), ["text", "toman"])
for finding in result.findings:
    print(finding)
```

Use the .exe path on Windows, or your extracted release binary path. Other methods: audit_text(bytes), audit_jsonl(bytes), candidates_csv(bytes, columns). Results are immutable coordinate-only dataclasses; candidate columns are one-based, distinct, at most eight. Exit 0 means no findings/candidates, 1 means findings; any other engine status or malformed output raises redacted AuditError, never partial results. The SDK rejects unknown keys, duplicate decoded JSON keys, invalid schema versions and invalid coordinate ranges. Input 1 MiB, output 8 MiB, 50,000 report rows, 15-second child deadline. The helper is not a sandbox for untrusted executables or their descendants. No PyPI publication or production migration support.

Build with cargo build --locked then run python scripts/test_fi_sdk.py. CI requires real composite-capable CLI tests on all three supported host runners.

## فارسی
رابط محلی پایتون با موتور Rust و محدودکننده فرایند موجود ارتباط برقرار می‌کند. مسیر فایل اجرایی معتبر را مشخص کنید و داده UTF-8 را به صورت bytes به متد ممیزی بدهید. خروجی فقط مختصات و شناسه قوانین یا گروه‌های تطابق را دارد؛ هیچ تغییر یا ادغام خودکار انجام نمی‌شود. گزارش ناقص یا نامعتبر با AuditError رد می‌شود. محدودیت‌های ورودی، خروجی و زمان بالا اعمال می‌شوند. بسته هنوز در PyPI منتشر نشده است.

طراحی و برنامه‌نویسی: م. امین عسکری | AminAskariX.ir

**PERSIAN ROOTS. DIGITAL FUTURE.**  
ریشه‌های ایرانی، آینده دیجیتال.
