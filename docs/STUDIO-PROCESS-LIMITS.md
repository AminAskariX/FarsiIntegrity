# Studio bridge process limits / محدودیت پردازش استودیو

The loopback bridge accepts at most 64 KiB of input and captures at most 8 MiB of raw CLI stdout with a 15-second deadline. Oversized or failed requests return a generic HTTP 422. JSON escaping can increase the final response size. The trusted CLI runs in the built Studio directory; this is not a sandbox and does not contain descendant processes.

پل محلی استودیو حداکثر ۶۴ کیبی‌بایت ورودی و ۸ مِبی‌بایت خروجی خام موتور را با مهلت ۱۵ ثانیه می‌پذیرد. خطاها با پاسخ عمومی ۴۲۲ بازگردانده می‌شوند. اندازه پاسخ JSON ممکن است بیشتر باشد. این سازوکار محیط ایزوله امنیتی نیست و فرایندهای فرزند را مهار نمی‌کند.

طراحی و برنامه‌نویسی: م. امین عسکری | AminAskariX.ir
