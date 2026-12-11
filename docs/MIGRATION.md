# Approved SQLite copy migration / مهاجرت تأییدشده روی کپی SQLite

Restricted local workflow, Python 3.12+ and a trusted compiled Rust engine. Only one ordinary non-primary-key text column of a trusted offline static SQLite snapshot is supported. Never writes the original or replaces a live database. No network, automatic merging, PostgreSQL/MySQL writes or GUI execution.

## 1. Prepare and review
```sh
python scripts/sqlite_migration.py --db snapshot.db --binary target/release/farsiintegrity plan --table customers --column name --digits ascii > approval.json
```
The plan runs the exact export operation in private temporary storage and discards the temporary copy. It rejects constraint failures, collisions, unsupported schema, and resource limits before issuing an approval plan. Review the selected table/column, policy, source and engine SHA-256, scanned/text/changed counts, and approval_sha256. Table and column names are explicit local metadata; no original cell values are in the plan. The snapshot and generated copy contain private data: use trusted restricted directories, encrypted storage if needed, and appropriate backups. Temporary file deletion is not secure erasure.

## 2. Explicitly approve and export
```sh
python scripts/sqlite_migration.py --db snapshot.db --binary target/release/farsiintegrity apply --plan approval.json --approve APPROVAL_SHA256 --output normalized-new.db
```
Replace APPROVAL_SHA256 with the exact digest from the reviewed plan. Windows uses the .exe engine and UTF-8 plan-file encoding (e.g. PowerShell 7 or cmd redirection; avoid UTF-16 output). The wrapper verifies strict plan schema and digest, snapshot bytes, executable bytes, and exact re-execution counts. It publishes only a new file using exclusive creation and returns a receipt with output SHA-256. Existing destinations, sidecars, stale snapshot, different engine, altered plan and collisions are rejected. The output is a committed copy, not a production migration. Keep the original unchanged and independently verify the new copy before any deployment.

The SHA-256 approval binds content but is not a signature, user identity or authorization boundary against a malicious local process; use an explicitly trusted static engine, source, plan and private destination directory without concurrent modification. The 32 MiB database and 100,000 row bounds apply; 60 seconds per engine operation, extra temporary storage and memory required. Interruption can leave a partial output; only a successful receipt and verified output hash establish completion. Do not treat a candidate review as authorization. The low-level export primitive does not enforce the wrapper's approval.

## فارسی
ابتدا طرح را روی نسخه پشتیبان مستقل و ثابت بسازید. پس از بررسی نام جدول و ستون، نوع نرمال‌سازی، تعداد تغییرات و هش فایل‌ها، هش تأیید طرح را صریحاً در مرحله apply وارد کنید. طرح مجدداً بررسی و عملیات روی کپی جداگانه اجرا می‌شود؛ خروجی فقط فایل جدید است و فایل موجود بازنویسی نمی‌شود. برخورد مقادیر متفاوت، محدودیت‌های پایگاه داده و تغییر فایل منبع یا باینری مانع خروجی هستند. این روش جایگزین امضای دیجیتال یا احراز هویت فرد نیست و هیچ جایگزینی خودکار پایگاه داده اصلی ندارد.

طراحی و برنامه‌نویسی: م. امین عسکری | AminAskariX.ir

**PERSIAN ROOTS. DIGITAL FUTURE.**  
ریشه‌های ایرانی، آینده دیجیتال.

## 3. Independently verify before any deployment
Save the apply stdout as UTF-8 `receipt.json`, then follow [independent migration verification](MIGRATION-VERIFY.md). The verifier checks the expected row-level changes and unchanged tables even if an output checksum was rewritten. Keep the original snapshot as the recovery point.

The independent verifier is also mandatory inside both plan and apply before any output is published. This deliberately narrows supported snapshots to the verifier's documented schema and row limits (including rejection of generated columns outside the selected table). Keep the separate post-export verification step: it checks the actual published bytes. The verifier adds a cooperative 30-second query/comparison deadline and private temporary copies. در هر دو مرحله طرح و اجرا، اعتبارسنج مستقل پیش از انتشار خروجی اجباری است؛ دامنه ساختارهای پشتیبانی‌شده محدودتر می‌شود. بررسی مستقل فایل نهایی همچنان لازم است.
