# Streaming report / گزارش جریانی

JSON Lines, schema_version 1. Each finding has `line` (one-based physical line), `byte_offset` (zero-based UTF-8 offset), `code` (fixed rule ID). No source values. Empty output means no findings only if exit 0. Exit 1 means findings; exit 2 means invalid input or I/O error, possibly partial output. Do not treat partial output as a completed audit.

هر سطر گزارش یک شیء JSON مستقل است؛ شماره سطر از یک و موقعیت بایتی از صفر آغاز می‌شود. کد خروج ۲ یعنی ممیزی ناقص یا نامعتبر. سقف ورودی هر سطر ۱٬۰۴۸٬۵۷۶ بایت با احتساب پایان سطر است. گزارش حاوی متن اصلی نیست، اما موقعیت یافته‌ها نیز ممکن است حساس باشد.
