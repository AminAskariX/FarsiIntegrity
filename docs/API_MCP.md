# Local HTTP API and MCP / رابط HTTP و MCP محلی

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

HTTP 200 returns coordinate-only findings or candidate groups and exit_code 0 or 1. Errors return redacted diagnostics, not partial reports. Exact Host, no Origin or CORS, no caching or request logs. 2 MiB JSON, 1 MiB decoded UTF-8 input, 8 MiB child output, 50,000 report rows, 12 MiB serialized response, 10-second aggregate header/body deadlines, four concurrent handlers (admission waits up to 100 ms for a released slot; excess connections then close), 15-second engine deadline. API startup removes its token from the child environment. Token syntax does not prove entropy; generate securely. No TLS, multi-user isolation, rate limiting or hostile-local-process sandbox. Do not expose or proxy the service on a network. Clients themselves may retain or transmit input.

## فارسی

API فقط روی 127.0.0.1 و با توکن Bearer فعال است. ممیزی متن، CSV، JSONL و یافتن گروه‌های تطابق را انجام می‌دهد. درخواست شامل متن مجاز است، نه مسیر فایل یا دستور دلخواه. خروجی فقط مختصات و شناسه قوانین است. محدودیت زمان دریافت سرآیند و بدنه، تعداد اتصال، اندازه ورودی و خروجی اعمال می‌شود. هیچ تغییر داده یا مهاجرت انجام نمی‌شود. سرویس را روی شبکه منتشر نکنید.

طراحی و برنامه‌نویسی: م. امین عسکری | AminAskariX.ir

**PERSIAN ROOTS. DIGITAL FUTURE.**  
ریشه‌های ایرانی، آینده دیجیتال.

## MCP stdio compatibility preview

This limited implementation targets revision 2025-11-25: initialize, initialized notification, ping, tools/list and tools/call. No claim of newer protocol compatibility, complete conformance or official client testing. A trusted host launches the process; no network listener, no resources, prompts, sampling, tasks, server-initiated requests or migration tools.

```json
{"mcpServers":{"farsiintegrity":{"command":"python","args":["/absolute/path/scripts/fi_mcp.py","--binary","/absolute/path/farsiintegrity"]}}}
```

All four read-only tools accept explicit authorized source content and validated policy or column arrays. Tools require completed handshake; notifications do not run audits. JSON-RPC is newline-framed, UTF-8, max 2 MiB per request; oversized/incomplete frames close the session. Result is JSON in a text item; errors are redacted. IDs are echoed by protocol, so never put private data in IDs. The trusted host can retain or transmit source arguments. No independent stdio authentication: rely on process ownership. Use only a trusted client and explicit user consent. See [lifecycle](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle), [tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools), [transport](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports).

### فارسی
پیش‌نمایش MCP محلی بر پایه stdio و نسخه پروتکل 2025-11-25 است. چهار ابزار فقط‌خواندنی پس از دست‌دهی فعال می‌شوند؛ هیچ ابزار تغییر داده یا دسترسی به مسیر فایل وجود ندارد. میزبان ممکن است داده ورودی را ذخیره یا منتقل کند. تنها با میزبان مورد اعتماد و مجوز صریح کاربر استفاده کنید. سازگاری با نسخه‌های جدیدتر و کلاینت رسمی هنوز اثبات نشده است.

## Official client interoperability gate
A separate host-matrix workflow installs official Python SDK version 1.29.0, whose tagged source advertises protocol 2025-11-25. It launches the actual server over stdio, negotiates the protocol, pings, lists read-only tools, and checks all four Rust operations, clean results and redacted errors. The SDK is test-only; the server remains standard-library Python. Transitive client test dependencies are not locked. No newer revision or full host compatibility is implied. See the [official SDK tag](https://github.com/modelcontextprotocol/python-sdk/tree/v1.29.0) and exact-commit CI results.

آزمون مستقل سازگاری با SDK رسمی نسخه 1.29.0 به CI سه سیستم‌عامل اضافه شد. نتیجه اجرای CI ملاک تأیید است؛ پشتیبانی از تمام میزبان‌ها یا نسخه‌های جدیدتر ادعا نمی‌شود.
