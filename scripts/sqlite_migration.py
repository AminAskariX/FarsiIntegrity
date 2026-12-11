"""Explicitly approved, new-file-only SQLite normalization; trusted offline sources."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import tempfile
from bounded_process import run_bounded, ProcessLimitError
from fi_sdk import AuditError, pairs, reject_constant, integer, require
from verify_migration import verify, VerificationError

MAX_DB=32*1024*1024
MAX_ENGINE=128*1024*1024
MAX_PLAN=64*1024
DIGITS=("preserve","ascii","persian")
HEX=re.compile(r"[0-9a-f]{64}",re.ASCII)
SIDECARS=("-wal","-shm","-journal")
FIELDS={"schema_version","kind","source_sha256","engine_sha256","table","column","digits","scanned","text_rows","changed","approval_sha256"}

def canonical(value):
    return json.dumps(value,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":")).encode("ascii")

def digest(value):
    return hashlib.sha256(value).hexdigest()

def file_hash(path,limit):
    require(path.is_file())
    h=hashlib.sha256()
    size=0
    with path.open("rb") as f:
        while chunk:=f.read(65536):
            size+=len(chunk)
            require(size<=limit)
            h.update(chunk)
    require(size>0)
    return h.hexdigest()

def no_sidecars(path):
    require(not any(os.path.lexists(str(path)+suffix) for suffix in SIDECARS))

def read_bounded(path,limit):
    require(path.is_file())
    with path.open("rb") as f:
        data=f.read(limit+1)
    require(0<len(data)<=limit)
    return data

def selection(table,column,digits):
    for name in (table,column):
        require(type(name) is str and 0<len(name.encode("utf-8"))<=4096 and "\0" not in name)
    require(digits in DIGITS)

def counts(value):
    require(integer(value.get("scanned"),0,100000) and integer(value.get("text_rows"),0,value["scanned"]) and integer(value.get("changed"),0,value["text_rows"]))

def decode(raw):
    try:
        value=json.loads(raw.decode("utf-8",errors="strict"),object_pairs_hook=pairs,parse_constant=reject_constant)
        require(type(value) is dict)
        return value
    except (ValueError,TypeError,RecursionError):
        raise AuditError("invalid migration JSON") from None

def validate_plan(plan,approval):
    require(type(plan) is dict and set(plan)==FIELDS and type(plan["schema_version"]) is int and plan["schema_version"]==1 and plan["kind"]=="sqlite_copy_plan")
    for key in ("source_sha256","engine_sha256","approval_sha256"):
        require(type(plan[key]) is str and HEX.fullmatch(plan[key]) is not None)
    require(type(approval) is str and HEX.fullmatch(approval) is not None)
    expected=digest(canonical({k:v for k,v in plan.items() if k!="approval_sha256"}))
    require(expected==plan["approval_sha256"]==approval)
    selection(plan["table"],plan["column"],plan["digits"])
    counts(plan)

def source_bytes(source):
    no_sidecars(source)
    raw=read_bounded(source,MAX_DB)
    require(len(raw)>=100 and raw[:16]==b"SQLite format 3\0" and raw[18:20]==b"\1\1")
    no_sidecars(source)
    return raw

def run_copy(binary,staged,output,table,column,digits):
    result=run_bounded([str(binary),"export-sqlite-copy","--db",str(staged),"--table",table,"--column",column,"--digits",digits,"--output",str(output)],input=b"",max_output=4096,timeout=60)
    require(result.returncode==0)
    report=decode(result.stdout)
    require(set(report)=={"schema_version","kind","source_written","copy_committed","scanned","text_rows","changed","rollback_verified"})
    require(type(report["schema_version"]) is int and report["schema_version"]==1 and report["kind"]=="normalized_copy" and report["source_written"] is False and report["copy_committed"] is True and report["rollback_verified"] is True)
    counts(report)
    return {k:report[k] for k in ("scanned","text_rows","changed")}

def build_plan(source,binary,table,column,digits,approved=None,output=None):
    selection(table,column,digits)
    source=Path(source).resolve(strict=True)
    # Preserve executable aliases. The selected engine and its directory must be trusted.
    binary=Path(binary).absolute()
    raw=source_bytes(source)
    source_sha=digest(raw)
    engine_sha=file_hash(binary,MAX_ENGINE)
    plan={"schema_version":1,"kind":"sqlite_copy_plan","source_sha256":source_sha,"engine_sha256":engine_sha,"table":table,"column":column,"digits":digits}
    if approved is not None:
        require(all(approved[k]==v for k,v in plan.items()))
    # Test the exact export primitive in private temporary storage, also in plan mode.
    # This rejects constraints/collisions/unsupported schemas before approval.
    with tempfile.TemporaryDirectory(prefix="fi-migration-") as tmp:
        staged=Path(tmp)/"source.db"
        staged.write_bytes(raw)
        del raw
        candidate=Path(tmp)/"candidate.db"
        plan.update(run_copy(binary,staged,candidate,table,column,digits))
        require(file_hash(staged,MAX_DB)==source_sha and file_hash(binary,MAX_ENGINE)==engine_sha)
        require(digest(source_bytes(source))==source_sha)
        payload=source_bytes(candidate)
        plan["approval_sha256"]=digest(canonical(plan))
        # Independently validate the candidate before offering a plan or
        # publishing any bytes. The provisional receipt is private to this run.
        provisional={"schema_version":1,"kind":"sqlite_copy_receipt",
                     "approval_sha256":plan["approval_sha256"],"source_sha256":source_sha,
                     "engine_sha256":engine_sha,"output_sha256":digest(payload),
                     "source_written":False,"copy_committed":True,"changed":plan["changed"]}
        verification=verify(staged,candidate,binary,plan,provisional,plan["approval_sha256"])
        require(verification["expected_values_verified"] is True)
        require(digest(source_bytes(source))==source_sha)
        if approved is None:
            return plan
        require(plan==approved)
        # Exclusive destination; never overwrite any file, including the original.
        output=Path(output).absolute()
        no_sidecars(output)
        fd=os.open(output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        try:
            with os.fdopen(fd,"wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            output_sha=file_hash(output,MAX_DB)
            require(output_sha==digest(payload))
            no_sidecars(output)
            require(digest(source_bytes(source))==source_sha)
        except BaseException:
            # Remove only our newly created output in a trusted static directory.
            try:output.unlink()
            except OSError:pass
            raise
        return {"schema_version":1,"kind":"sqlite_copy_receipt","approval_sha256":plan["approval_sha256"],"source_sha256":source_sha,"engine_sha256":engine_sha,"output_sha256":output_sha,"source_written":False,"copy_committed":True,"changed":plan["changed"]}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",required=True,type=Path)
    parser.add_argument("--binary",required=True,type=Path)
    sub=parser.add_subparsers(dest="command",required=True)
    p=sub.add_parser("plan")
    p.add_argument("--table",required=True)
    p.add_argument("--column",required=True)
    p.add_argument("--digits",choices=DIGITS,required=True)
    a=sub.add_parser("apply")
    a.add_argument("--plan",required=True,type=Path)
    a.add_argument("--approve",required=True)
    a.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    try:
        if args.command=="plan":
            result=build_plan(args.db,args.binary,args.table,args.column,args.digits)
        else:
            approved=decode(read_bounded(args.plan,MAX_PLAN))
            validate_plan(approved,args.approve)
            result=build_plan(args.db,args.binary,approved["table"],approved["column"],approved["digits"],approved,args.output)
        print(canonical(result).decode("ascii"))
        return 0
    except (AuditError,VerificationError,ProcessLimitError,OSError,ValueError,TypeError,KeyError,RecursionError,sqlite3.Error):
        print("Migration rejected; verify approval, static source, engine, constraints and new destination. Discard incomplete output.",file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
