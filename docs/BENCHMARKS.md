# Measured workload checks / سنجش عملکرد

Main-branch release-engine jobs run three repetitions of each synthetic workload: 1,000,000 clean typed CSV records, 100,000 JSONL records with exactly 1,000 Unicode findings, and 100,000 two-column CSV records yielding 50,000 candidate pairs. Every report row is checked against its expected coordinates, not only its exit status. The child has a 90-second deadline and 16 MiB output cap per run. A failure prevents package upload.

The JSON report records binary SHA-256, platform, input/output byte and row counts, all timing samples, median wall-clock seconds and records/second. Timings include process startup and bounded pipe I/O; Python fixture generation and post-run verification are excluded. This is not a CPU-only microbenchmark, peak-memory measurement, database throughput claim or maximum capacity guarantee. Host results depend on CI runner load. No fabricated baseline or arbitrary speed threshold. Retrieve actual benchmark JSON from successful exact-commit host artifacts.

Run locally on a release build: `python scripts/benchmark.py --binary target/release/farsiintegrity --output benchmark.json` (Windows .exe). The input is synthetic and no private source data is used.

## فارسی
سه سناریوی ساختگی روی باینری Release اجرا می‌شوند: یک میلیون ردیف CSV نوع‌دار سالم، صد هزار ردیف JSONL با هزار یافته و صد هزار ردیف تطابق دو ستونه با پنجاه هزار گروه. هر نتیجه با مختصات مورد انتظار مقایسه می‌شود. گزارش زمان واقعی، میانه سه اجرا، نرخ ردیف بر ثانیه و SHA-256 باینری را ثبت می‌کند. مهلت هر اجرا ۹۰ ثانیه است. این آزمون سنجش حافظه یا ظرفیت قطعی پایگاه‌های داده نیست؛ نتایج واقعی در فایل JSON خروجی CI قرار می‌گیرند.

طراحی و برنامه‌نویسی: م. امین عسکری | AminAskariX.ir

**PERSIAN ROOTS. DIGITAL FUTURE.**  
ریشه‌های ایرانی، آینده دیجیتال.

## Measured baseline — 2026-12-11

[Raw independent Linux x86_64 measurements](benchmarks/b744631-linux-x64.json), using the binary from successful CI 48737528873, commit `b744631`. Both Linux ZIP sidecar hashes and ZIP CRCs passed. All nine benchmark runs matched exact expected report coordinates and groups. This baseline does not measure current HEAD, peak memory or production database workloads.

## Resource baseline and admission regression
[Raw Linux measurements](benchmarks/resource-baseline-b744631-linux.json) were obtained from the earlier b744631 release binary and local API fixture. Three repetitions each at 100k, 1M and 5M clean CSV rows used at most 1704 KiB child RSS. Extended API trial initially disconnected; unmodified repeat and patched repeat each verified 9,000 responses. A controlled semaphore test reproduced premature rejection during brief slot turnover and passed with bounded 100 ms admission wait; this does not prove the initial disconnect's cause. Patched local repeat: 607.5 requests/s, median 6.053 ms, p95 7.183 ms, peak API process RSS 98,352 KiB. No peak process-tree or production load claim. Run on Linux with GNU time: `python scripts/benchmark_resources.py --binary target/release/farsiintegrity --output resources.json --requests-per-worker 3000`. This is an optional measured stress workload, not a required deterministic CI speed gate. CI does require both deterministic capacity regressions on each host.

در آزمون قبلی لینوکس، پردازش CSV سالم تا پنج میلیون رکورد با حداکثر RSS موتور ۱۷۰۴ KiB اندازه‌گیری شد. آزمایش بار اولیه API یک قطع اتصال داشت؛ تکرار قبل و بعد اصلاح هر دو ۹۰۰۰ پاسخ صحیح ثبت کردند. آزمون کنترل‌شده علت احتمالی رد زودهنگام را بازتولید کرد، اما علت قطع اولیه قطعی نیست. اعداد مربوط به همان باینری و شرایط آزمون هستند.
