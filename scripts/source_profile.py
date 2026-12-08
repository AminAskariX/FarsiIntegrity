"""Local-only, read-only SQL profile dispatcher. Never accepts arbitrary SQL."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import postgres_adapter as pg
import mysql_adapter as my
from db_audit import require, InvalidSource

def unique(pairs):
    result={}
    for key,value in pairs:
        require(key not in result)
        result[key]=value
    return result

def load_profile(path):
    with Path(path).open("rb") as stream:
        raw=stream.read(8193)
    require(len(raw)<=8192)
    p=json.loads(raw.decode("utf-8"),object_pairs_hook=unique)
    require(isinstance(p,dict) and type(p.get("version")) is int and p["version"]==1)
    engine=p.get("engine")
    require(engine in ("postgres","mysql"))
    keys={"version","engine","client","schema"}
    if engine=="mysql":
        keys.add("defaults")
    require(set(p)==keys)
    for key in keys-{"version"}:
        require(isinstance(p[key],str) and 0<len(p[key])<=4096 and "\x00" not in p[key])
    for key in keys & {"client","defaults"}:
        require(Path(p[key]).is_absolute() and Path(p[key]).is_file())
    if engine=="postgres":
        pg.identifier(p["schema"])
        require(not p["schema"].lower().startswith("pg_") and p["schema"].lower()!="information_schema")
    else:
        my.schema_identifier(p["schema"])
    return p

def execute(p,operation,table=None,column=None,binary=None):
    require(isinstance(p,dict) and p.get("engine") in ("postgres","mysql"))
    require(operation in ("discover","columns","audit"))
    require((table is not None)==(operation!="discover"))
    require((column is not None)==(operation=="audit"))
    require((binary is not None)==(operation=="audit"))
    adapter=pg if p["engine"]=="postgres" else my
    if table is not None:
        adapter.identifier(table)
    if column is not None:
        adapter.identifier(column)
    args=[p["client"]]
    if adapter is my:
        args.append(p["defaults"])
    if operation=="audit":
        require(Path(binary).is_absolute() and Path(binary).is_file())
        return adapter.audit(*args,binary,p["schema"],table,column)
    if operation=="columns":
        return adapter.columns(*args,p["schema"],table,False)
    return adapter.discover(*args,p["schema"],False)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile",required=True,type=Path)
    sub=parser.add_subparsers(dest="operation",required=True)
    sub.add_parser("discover")
    sub.add_parser("columns").add_argument("--table",required=True)
    a=sub.add_parser("audit")
    a.add_argument("--table",required=True)
    a.add_argument("--column",required=True)
    a.add_argument("--binary",required=True,type=Path)
    args=parser.parse_args()
    try:
        p=load_profile(args.profile)
        rows=execute(p,args.operation,getattr(args,"table",None),getattr(args,"column",None),getattr(args,"binary",None))
        for row in rows:
            print(json.dumps(row,ensure_ascii=True,separators=(",",":")))
        return int(args.operation=="audit" and bool(rows))
    except (InvalidSource,OSError,ValueError,TypeError,KeyError,RecursionError,subprocess.TimeoutExpired):
        print("Source profile operation rejected",file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
