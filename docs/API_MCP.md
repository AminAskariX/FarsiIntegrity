# Local HTTP API / رابط HTTP محلی

Optional Python 3.12+ standard-library service over the trusted Rust CLI and SDK. It accepts explicit source text only; no file paths, arbitrary commands, SQL, writes, migration or automatic merges. Start on IPv4 loopback:

```sh
export FI_API_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
python scripts/fi_api.py --binary target/debug/farsiintegrity --port 4175
```

All endpoints require Authorization: Bearer <token>. Supply the same token securely to the client without logging or committing it. Windows users use the .exe path and their shell's environment syntax.

| Method | Path | JSON body |
|---|---|---|
| GET | /v1/health | none |
| POST | /v1/audit_text | source |
| POST | /v1/audit_csv | source, optional policies |
| POST | /v1/audit_jsonl | source |
| POST | /v1/candidates_csv | source, columns |

HTTP 200 returns coordinate-only findings or candidate groups and exit_code 0 or 1. Errors return redacted diagnostics, not partial reports. Exact Host, no Origin or CORS, no caching or request logs. 2 MiB JSON, 1 MiB decoded UTF-8 input, 8 MiB child output, 50,000 report rows, 12 MiB serialized response, 10-second aggregate header/body deadlines, four concurrent handlers (excess connections close), 15-second engine deadline. API startup removes its token from the child environment. Token syntax does not prove entropy; generate securely. No TLS, multi-user isolation, rate limiting or hostile-local-process sandbox. Do not expose or proxy the service on a network. Clients themselves may retain or transmit input.

## فارسی

API فقط روی 127.0.0.1 و با توکن Bearer فعال است. ممیزی متن، CSV، JSONL و یافتن گروه‌های تطابق را انجام می‌دهد. درخواست شامل متن مجاز است، نه مسیر فایل یا دستور دلخواه. خروجی فقط مختصات و شناسه قوانین است. محدودیت زمان دریافت سرآیند و بدنه، تعداد اتصال، اندازه ورودی و خروجی اعمال می‌شود. هیچ تغییر داده یا مهاجرت انجام نمی‌شود. سرویس را روی شبکه منتشر نکنید.

طراحی و برنامه‌نویسی: م. امین عسکری | AminAskariX.ir

**PERSIAN ROOTS. DIGITAL FUTURE.**  
ریشه‌های ایرانی، آینده دیجیتال.
