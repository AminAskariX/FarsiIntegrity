# Independent migration verification / اعتبارسنج مستقل مهاجرت

After an approved SQLite copy migration, retain the original snapshot, plan, exact approved digest, receipt and trusted engine. Before considering a manual deployment, run:

```sh
python scripts/verify_migration.py --source snapshot.db --output normalized-new.db --binary target/release/farsiintegrity --plan approval.json --receipt receipt.json --approve APPROVAL_SHA256
```

The receipt is the JSON stdout of the apply command. Use UTF-8. The verifier checks strict plan/receipt schemas, source/output/engine SHA-256, canonical approval hash, original schema and application metadata, SQLite integrity and foreign keys, table inventories and type-sensitive row digests. It independently computes conservative normalization for the approved column and checks all other values and rowids; unaffected WITHOUT ROWID tables use row-digest multisets. A rewritten output hash alone cannot conceal unexpected data changes. It never writes the supplied original/output or executes the supplied binary. Private temporary copies are opened read-only, with query_only, trusted_schema OFF and a cooperative 30-second query/comparison deadline.

Limits: 32 MiB per database, 100,000 rows total, 1024 tables/columns, 8192 schema entries, 1 MiB SQLite value/row limit, 16 MiB normalization payload. Unsupported triggers, virtual tables, generated columns and internal statistical tables are rejected; sqlite_sequence is compared when present. Trusted static snapshots and directories only; Python 3.12+ with compatible SQLite. SQLite versions/collations/extensions can differ and cause fail-closed rejection. Hashes are not signatures or authenticated approval. Temporary deletion is not secure erasure. This is not a general database equivalence proof or automatic production deployment. A successful JSON report applies only to the exact checked files. Exit 2 means retain the original and do not deploy the copy.

## فارسی
پس از اجرای طرح تأییدشده، فایل اصلی، خروجی، طرح، رسید و باینری را نگه دارید. دستور بالا هش‌ها، ساختار، کلیدهای خارجی، سلامت پایگاه و تمام رکوردهای قابل پشتیبانی را مقایسه می‌کند. نرمال‌سازی ستون منتخب مستقل محاسبه می‌شود؛ تغییر در سایر ستون‌ها و جداول یا حذف رکورد حتی با هش تازه رد می‌شود. هیچ فایل ورودی تغییر نمی‌کند. مقایسه در محدوده مشخص و روی کپی‌های موقت فقط‌خواندنی است. نتیجه موفق مجوز جایگزینی خودکار پایگاه داده زنده نیست.

طراحی و برنامه‌نویسی: م. امین عسکری | AminAskariX.ir

**PERSIAN ROOTS. DIGITAL FUTURE.**  
ریشه‌های ایرانی، آینده دیجیتال.

The migration wrapper invokes this verifier automatically on its temporary candidate in both plan and apply. The standalone command remains necessary for independent checking of the delivered file, using the saved receipt and reviewed digest.
