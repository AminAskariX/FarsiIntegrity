
# Release engineering / مهندسی انتشار

Main-branch CI tests the Rust core on Linux, Windows and macOS, runs packaging unit tests, then builds and archives the host binary with documentation, license and the lockfile resolved by that job. Each archive has a SHA-256 sidecar. Artifacts are temporary CI outputs, not GitHub Releases. No workflow automatically publishes a stable version. The committed Cargo.lock is byte-identical across the three verified development archives from CI run 48093078521. CI now enforces --locked; toolchain pinning and independent reproducible build checks remain outstanding.

Before a stable release:
- Complete roadmap acceptance, including read-only database adapters, schema/matching policies, migration simulation and rollback, Studio/API/MCP, security and measured scale benchmarks.
- Review the committed dependency lockfile, pin supported toolchain versions, audit dependencies and verify provenance.
- Verify every CI matrix job on the intended release commit; independently check each archive and SHA-256; test installation and execution on supported hosts.
- Finalize bilingual guides and changelog, tag the exact verified commit, create a public GitHub Release with verified artifacts and validate download URLs.
- Never label an incomplete build v1.0.0 Stable.

## فارسی

CI شاخه اصلی پس از آزمون‌ها بسته اجرایی میزبان را با مستندات، مجوز، فایل قفل همان اجرا و فایل SHA-256 تولید می‌کند. این بسته‌ها موقت هستند و به معنی انتشار رسمی نیستند. فایل قفل از سه بسته موفق و یکسان استخراج و در مخزن ثبت شد. بازتولید کامل ساخت و اعتبارسنجی نصب مستقل همچنان لازم است.

انتشار پایدار تنها پس از تحقق معیارهای نقشه راه، آزمون امنیت و کارایی، تأیید همه سیستم‌عامل‌ها، ثبت فایل قفل، بررسی مستقل بسته‌ها و مستندات کامل دوزبانه انجام می‌شود.

Main-branch host jobs now also build a locked Studio and create distinct portable desktop archives with checksum sidecars. A real extracted-bundle smoke test is required before artifact upload. These browser-based Python launcher bundles are not Tauri installers, signed/notarized binaries, or stable releases. See [desktop guide](DESKTOP.md).

Host package gates independently verify the SHA-256 sidecar, archive inventory, regular-file permissions and each member hash against exact local build inputs, then smoke-test the extracted portable bundle. A rewritten checksum alone cannot hide a member mismatch. Synthetic release-engine measurements are uploaded with host artifacts; see [benchmarks](BENCHMARKS.md). These are build-local checks, not signed provenance or independent reproducible binary builds.

The separate Security dependency audit workflow must also succeed for the exact release commit. Review its RustSec/npm JSON reports; no advisory scan substitutes for source review, bundled native dependency review or independent installation tests. See [security model](SECURITY.md).

## Exact-commit technical readiness
After all six push workflows succeed on the selected current main commit, manually dispatch Exact commit release readiness on main. Its read-only GitHub token verifies the latest matching push run for each required workflow, downloads the exact Rust CI artifacts for Linux-X64, Windows-X64 and macOS-ARM64, checks inventory, SHA-256, ZIP member modes and CRC, matching desktop/CLI binaries, and benchmark correctness tied to each binary. It rechecks main, run ID and attempt number before producing a JSON receipt; even a successful same-ID rerun invalidates a concurrent verification. Expired artifacts, failure, in-progress attempts, branch advancement or mismatched digests fail the gate. The workflow never tags or publishes a release. This is a technical gate, not a complete security audit or completion of native installers and production migration. Review remaining roadmap items before publishing.

آزمون آمادگی انتشار را فقط پس از موفقیت شش گردش‌کار روی همان Commit شاخه اصلی اجرا کنید. بسته‌های سه سیستم‌عامل، هش‌ها و گزارش عملکرد بررسی می‌شوند؛ هیچ تگ یا انتشار خودکاری انجام نمی‌شود. نتیجه موفق این مرحله جایگزین تکمیل نقشه راه و بررسی انسانی نیست.
