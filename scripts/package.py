"""Package a tested host binary with documentation and SHA-256."""
import argparse
import hashlib
from pathlib import Path
import re
import zipfile

DOCS = ("README.md", "LICENSE", "Cargo.lock", "CHANGELOG.md",
        "docs/README.fa.md", "docs/REPORTS.md", "docs/CSV.md",
        "docs/SCHEMA.md", "docs/DISCOVERY.md", "docs/JSONL.md",
        "docs/CANDIDATES.md", "docs/RELEASE.md", "docs/SQLITE.md",
        "docs/ROADMAP.md", "docs/PROGRESS.md", "docs/assets/hero.svg",
        "docs/XLSX.md", "scripts/xlsx_adapter.py",
        "docs/POSTGRES.md", "scripts/postgres_adapter.py", "scripts/db_audit.py", "scripts/bounded_process.py",
        "docs/MYSQL.md", "scripts/mysql_adapter.py", "docs/SQL-COLUMNS.md",
        "docs/SOURCE-PROFILES.md", "scripts/source_profile.py",
        "docs/SDK.md", "scripts/fi_sdk.py",
        "docs/API_MCP.md", "scripts/fi_service.py", "scripts/fi_api.py", "scripts/fi_mcp.py", "scripts/studio_sources.py", "scripts/studio_bridge.py",
        "docs/STUDIO.md", "docs/STUDIO-PROCESS-LIMITS.md", "docs/DESKTOP.md", "docs/BENCHMARKS.md", "scripts/benchmark.py", "docs/SECURITY.md", "scripts/benchmark_resources.py", "scripts/sqlite_migration.py", "docs/MIGRATION.md", "scripts/verify_migration.py", "docs/MIGRATION-VERIFY.md")


def package(root: Path, platform: str, output: Path, windows: bool, desktop: bool = False):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", platform):
        raise ValueError("Invalid platform label")
    name = "farsiintegrity.exe" if windows else "farsiintegrity"
    sources = {name: root / "target" / "release" / name}
    sources.update({p: root / p for p in DOCS})
    if desktop:
        sources["scripts/desktop.py"]=root/"scripts"/"desktop.py"
        dist=root/"studio"/"dist"
        assets=dist/"assets"
        if dist.is_symlink() or assets.is_symlink() or not assets.is_dir():
            raise ValueError("Invalid Studio build directory")
        sources["studio/dist/index.html"]=dist/"index.html"
        files=sorted(assets.iterdir())
        if not files or len(files)>128 or not any(p.suffix==".js" for p in files):
            raise ValueError("Invalid Studio asset inventory")
        for p in files:
            if not re.fullmatch(r"[A-Za-z0-9_.-]+",p.name) or p.suffix not in {".js",".css",".svg",".png",".woff2"}:
                raise ValueError("Unsupported Studio asset")
            sources["studio/dist/assets/"+p.name]=p
        if sum(p.stat().st_size for k,p in sources.items() if k.startswith("studio/dist/"))>32*1024*1024:
            raise ValueError("Studio assets exceed package limit")
    for source in sources.values():
        if not source.is_file() or source.is_symlink() or source.stat().st_size == 0:
            raise ValueError("Missing or invalid package input: " + source.name)
    output.mkdir(parents=True, exist_ok=True)
    label="farsiintegrity-desktop" if desktop else "farsiintegrity"
    archive = output / f"{label}-{platform}.zip"
    checksum = archive.with_suffix(".zip.sha256")
    if archive.exists() or checksum.exists():
        raise FileExistsError("Output already exists")
    with zipfile.ZipFile(archive, "x") as z:
        for member, source in sources.items():
            entry = zipfile.ZipInfo(member)
            entry.create_system = 3
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = (0o100755 if member == name else 0o100644) << 16
            with source.open("rb") as stream, z.open(entry, "w") as dest:
                while chunk := stream.read(1024 * 1024):
                    dest.write(chunk)
    digest = hashlib.sha256()
    with archive.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    with checksum.open("x", encoding="ascii", newline="\n") as stream:
        stream.write(f"{digest.hexdigest()}  {archive.name}\n")
    return archive, checksum


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--platform", required=True)
    parser.add_argument("--windows", action="store_true")
    parser.add_argument("--desktop", action="store_true")
    parser.add_argument("--output", type=Path, default=Path("dist"))
    args = parser.parse_args()
    package(Path.cwd(), args.platform, args.output, args.windows, args.desktop)
