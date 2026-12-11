"""Read-only exact-commit release readiness. Never creates a tag or release."""
import argparse
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
import zipfile

WORKFLOWS=("ci.yml","studio.yml","postgres.yml","mysql.yml","security.yml","mcp-client.yml")
PLATFORMS=("Linux-X64","Windows-X64","macOS-ARM64")
SHA=re.compile(r"[0-9a-f]{40}",re.ASCII)
REPO=re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",re.ASCII)
MAX_ARCHIVE=128*1024*1024

def require(ok,message):
    if not ok:raise ValueError(message)

def select_run(rows,sha):
    matching=[r for r in rows if r.get("head_sha")==sha and r.get("head_branch")=="main" and r.get("event")=="push"]
    require(bool(matching),"required push run missing")
    latest=max(matching,key=lambda r:(r["run_number"],r["run_attempt"],r["id"]))
    require(latest.get("status")=="completed" and latest.get("conclusion")=="success","required push run is not successful")
    require(type(latest["id"]) is int and latest["id"]>0 and type(latest["run_attempt"]) is int and latest["run_attempt"]>0,"invalid run identity")
    return {"id":latest["id"],"attempt":latest["run_attempt"]}

def hash_stream(stream,limit):
    digest=hashlib.sha256()
    size=0
    while chunk:=stream.read(65536):
        size+=len(chunk)
        require(size<=limit,"artifact exceeds limit")
        digest.update(chunk)
    return digest.hexdigest()

def verify_zip(path,binary):
    checksum=path.with_suffix(".zip.sha256")
    require(checksum.is_file() and checksum.stat().st_size<=1024,"missing or oversized sidecar")
    with path.open("rb") as stream:
        sha=hash_stream(stream,MAX_ARCHIVE)
    require(checksum.read_text(encoding="ascii").split()==[sha,path.name],"archive checksum mismatch")
    with zipfile.ZipFile(path) as z:
        infos=z.infolist()
        names=[x.filename for x in infos]
        require(len(names)==len(set(names)) and len(names)<=512 and binary in names,"invalid archive inventory")
        require(sum(x.file_size for x in infos)<=256*1024*1024,"archive payload too large")
        for i in infos:
            p=PurePosixPath(i.filename)
            require(not p.is_absolute() and ".." not in p.parts and "\\" not in i.filename and not i.is_dir() and not i.flag_bits&1,"invalid ZIP member")
            require(i.external_attr>>16==(0o100755 if i.filename==binary else 0o100644),"unexpected file mode")
            with z.open(i) as stream:
                member_sha=hash_stream(stream,MAX_ARCHIVE)
            if i.filename==binary:engine_sha=member_sha
        require({"README.md","LICENSE","Cargo.lock"}<=set(names),"required docs missing")
        return {"sha256":sha,"binary_sha256":engine_sha},set(names)

def verify_platform(folder,platform):
    binary="farsiintegrity.exe" if platform.startswith("Windows") else "farsiintegrity"
    cli=f"farsiintegrity-{platform}.zip"
    desktop=f"farsiintegrity-desktop-{platform}.zip"
    bench=f"benchmark-{platform}.json"
    expected={cli,desktop,cli+".sha256",desktop+".sha256",bench}
    require({p.name for p in folder.iterdir()}==expected,"unexpected host artifact inventory")
    a,anames=verify_zip(folder/cli,binary)
    b,bnames=verify_zip(folder/desktop,binary)
    require(a["binary_sha256"]==b["binary_sha256"],"different CLI and desktop engine")
    require(anames<=bnames and {"scripts/desktop.py","studio/dist/index.html"}<=bnames and any(n.startswith("studio/dist/assets/") and n.endswith(".js") for n in bnames),"desktop build missing")
    p=folder/bench
    require(p.stat().st_size<=65536,"benchmark report too large")
    report=json.loads(p.read_text(encoding="utf-8"))
    require(report.get("schema_version")==1 and report.get("synthetic_only") is True and report.get("binary_sha256")==a["binary_sha256"] and report.get("repetitions")==3,"benchmark not tied to artifact")
    expected_workloads={"csv_clean_million":(1000000,0),"jsonl_sparse_findings":(100000,1000),"composite_pairs":(100000,50000)}
    workloads=report["workloads"]
    require(len(workloads)==len(expected_workloads) and {w["name"] for w in workloads}==set(expected_workloads),"unexpected benchmark workloads")
    for w in workloads:
        require(w.get("correctness_verified") is True and (w["input_rows"],w["output_rows"])==expected_workloads[w["name"]],"incorrect benchmark result")
        samples=w["seconds_samples"]
        require(len(samples)==3 and all(type(s) in (int,float) and math.isfinite(s) and s>0 for s in samples),"invalid benchmark timing")
    return {"platform":platform,"cli":a,"desktop":b,"benchmark_sha256":hashlib.sha256(p.read_bytes()).hexdigest()}

def gh(*args):
    p=subprocess.run(["gh",*args],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=120,check=False)
    require(p.returncode==0 and len(p.stdout)<=8*1024*1024,"GitHub read operation failed")
    return p.stdout

def api(path):
    return json.loads(gh("api",path))

def run(repo,sha):
    require(REPO.fullmatch(repo) and SHA.fullmatch(sha),"invalid repo or commit")
    require(api(f"repos/{repo}/branches/main")["commit"]["sha"]==sha,"main is not the selected commit")
    runs={}
    for workflow in WORKFLOWS:
        rows=api(f"repos/{repo}/actions/workflows/{workflow}/runs?head_sha={sha}&branch=main&event=push&per_page=100")["workflow_runs"]
        runs[workflow]=select_run(rows,sha)
    rust=runs["ci.yml"]["id"]
    artifacts=api(f"repos/{repo}/actions/runs/{rust}/artifacts?per_page=100")["artifacts"]
    expected={"farsiintegrity-"+p for p in PLATFORMS}
    require(len(artifacts)==len(expected) and {a["name"] for a in artifacts}==expected and all(not a["expired"] for a in artifacts),"missing, duplicate or expired host artifacts")
    hosts=[]
    with tempfile.TemporaryDirectory(prefix="fi-release-gate-") as tmp:
        for platform in PLATFORMS:
            name="farsiintegrity-"+platform
            directory=Path(tmp)/platform
            directory.mkdir()
            gh("run","download",str(rust),"--repo",repo,"--name",name,"--dir",str(directory))
            hosts.append(verify_platform(directory,platform))
    require(api(f"repos/{repo}/branches/main")["commit"]["sha"]==sha,"main advanced during verification")
    # Recheck latest run attempts: rerun may have started while downloading.
    for workflow,identity in runs.items():
        rows=api(f"repos/{repo}/actions/workflows/{workflow}/runs?head_sha={sha}&branch=main&event=push&per_page=100")["workflow_runs"]
        require(select_run(rows,sha)==identity,"workflow changed during verification")
    return {"schema_version":1,"kind":"release_readiness","repository":repo,"commit":sha,"workflow_runs":runs,"hosts":hosts,"technical_gate_passed":True,"release_published":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",required=True)
    p.add_argument("--sha",required=True)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    result=run(a.repo,a.sha)
    with a.output.open("x",encoding="utf-8") as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write("\n")
    print("Exact-commit technical release readiness verified; no release was published.")

if __name__=="__main__":main()
