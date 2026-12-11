# Studio bridge process limits / محدودیت پردازش استودیو

The loopback bridge accepts at most 64 KiB of input and captures at most 8 MiB of raw CLI stdout with a 15-second deadline. Oversized or failed requests return a generic HTTP 422. The serialized UTF-8 JSON response is independently capped at 8 MiB; escaping can still increase its size before rejection. The trusted CLI runs in the built Studio directory; this is not a sandbox and does not contain descendant processes.

پل محلی استودیو حداکثر ۶۴ کیبی‌بایت ورودی و ۸ مِبی‌بایت خروجی خام موتور را با مهلت ۱۵ ثانیه می‌پذیرد. خطاها با پاسخ عمومی ۴۲۲ بازگردانده می‌شوند. اندازه پاسخ JSON ممکن است بیشتر باشد. این سازوکار محیط ایزوله امنیتی نیست و فرایندهای فرزند را مهار نمی‌کند.

طراحی و برنامه‌نویسی: م. امین عسکری | AminAskariX.ir

سقف پاسخ نهایی JSON با کدگذاری UTF-8 نیز مستقل از خروجی خام، ۸ مِبی‌بایت است. هر هدر Transfer-Encoding حتی با مقدار خالی رد می‌شود. این محدودیت مانع تخصیص موقت حافظه برای سریال‌سازی نیست.

Request bodies have a ten-second total read deadline; timeout returns HTTP 408. Headers also have a ten-second aggregate receive deadline.

مهلت کل دریافت بدنه درخواست ۱۰ ثانیه است؛ عبور از آن پاسخ ۴۰۸ دارد. مهلت کل دریافت سرآیند نیز ۱۰ ثانیه است.

The bridge permits at most four concurrent connection handlers; excess connections are closed without an HTTP response. Slow clients no longer block every other request, but four slow clients can still exhaust capacity. Connection limits are not authentication; audits separately require a session token.

حداکثر چهار اتصال همزمان پردازش می‌شوند؛ اتصال اضافی بدون پاسخ HTTP بسته می‌شود. چهار اتصال کند همچنان می‌توانند ظرفیت را اشغال کنند. احراز هویت جداگانه با توکن نشست انجام می‌شود.
