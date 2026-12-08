"""Read-only PostgreSQL discovery and bounded text-column audit via trusted psql/Rust."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

MAX_ROWS = 1000
MAX_TEXT = 4096
MAX_FINDINGS = 50_000
MAX_TABLES = 1024
CODES = {"unicode.arabic-letter", "unicode.arabic-digit", "unicode.bidi-control", "unicode.invisible"}

class InvalidSource(Exception):
    pass

def require(condition):
    if not condition:
        raise InvalidSource("invalid or unsupported source or limit exceeded")

def identifier(value):
    # Deliberately narrow identifier subset; no escaping or psql metacommands.
    require(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,62}", value) is not None)
    return '"' + value + '"'

def client(path):
    path = Path(path).resolve(strict=True)
    require(path.is_file())
    return str(path)

def query(psql, sql):
    env = os.environ.copy()
    # Do not let inherited options override read-only/session limits.
    env.update(PGCLIENTENCODING="UTF8", PGCONNECT_TIMEOUT="5",
               PGOPTIONS="-c default_transaction_read_only=on -c statement_timeout=10000 -c lock_timeout=3000 -c search_path=pg_catalog")
    proc = subprocess.run([client(psql), "-X", "-w", "-qAt", "-v", "ON_ERROR_STOP=1"],
                          input=("BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;\n"
                                 "SET LOCAL row_security=on;\n"+sql+"\nROLLBACK;\n").encode("utf-8"),
                          env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          timeout=20, check=False, shell=False)
    require(proc.returncode==0 and len(proc.stdout)<=32*1024*1024)
    return [json.loads(line) for line in proc.stdout.decode("utf-8", errors="strict").splitlines() if line]

def discover(psql, schema, names=False):
    identifier(schema)
    require(schema.lower() not in ("pg_catalog","information_schema") and not schema.lower().startswith("pg_"))
    rows = query(psql, f"""
SELECT json_build_object('name',c.relname,'columns',count(a.attnum))
FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
LEFT JOIN pg_attribute a ON a.attrelid=c.oid AND a.attnum>0 AND NOT a.attisdropped
WHERE n.nspname='{schema}' AND c.relkind='r' AND c.relpersistence<>'t'
AND has_table_privilege(c.oid,'SELECT')
GROUP BY c.relname ORDER BY c.relname COLLATE "C" LIMIT {MAX_TABLES+1};""")
    require(len(rows)<=MAX_TABLES)
    result=[]
    for i,r in enumerate(rows):
        require(isinstance(r,dict) and set(r)=={"name","columns"} and isinstance(r["name"],str)
                and type(r["columns"]) is int and 0<=r["columns"]<=1600)
        result.append({"schema_version":1,"table":i+1,"columns":r["columns"],
                       **({"name":r["name"]} if names else {})})
    return result

def audit(psql,binary,schema,table,column):
    s,t,c=map(identifier,(schema,table,column))
    require(schema.lower() not in ("pg_catalog","information_schema") and not schema.lower().startswith("pg_"))
    # Check metadata in the same read-only transaction. Only ordinary tables and
    # built-in text/varchar columns, not views, foreign tables, domains or expressions.
    rows=query(psql, f"""
SELECT EXISTS (
 SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
 JOIN pg_attribute a ON a.attrelid=c.oid
 WHERE n.nspname='{schema}' AND c.relname='{table}' AND c.relkind='r' AND c.relpersistence<>'t'
 AND a.attname='{column}' AND a.attnum>0 AND NOT a.attisdropped
 AND a.atttypid IN ('pg_catalog.text'::regtype,'pg_catalog.varchar'::regtype)
 AND has_column_privilege(c.oid,a.attnum,'SELECT')
) AS allowed
\gset
\if :allowed
SELECT CASE WHEN {c} IS NULL THEN json_build_object('kind','null')
 WHEN octet_length({c})>{MAX_TEXT} THEN json_build_object('kind','oversize')
 ELSE json_build_object('kind','text','value',{c}) END
FROM ONLY {s}.{t} LIMIT {MAX_ROWS+1};
\else
SELECT json_build_object('kind','unsupported');
\endif
""")
    require(len(rows)<=MAX_ROWS)
    findings=[]
    batch=[]
    size=0
    positions=[]
    lengths=[]
    def flush():
        if not batch:
            return
        proc=subprocess.run([client(binary),"audit-jsonl"],input=b"".join(batch),
                            stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=15,check=False,shell=False)
        require(proc.returncode in (0,1) and len(proc.stdout)<=16*1024*1024)
        lines=proc.stdout.splitlines()
        require((proc.returncode==0)==(not lines))
        for line in lines:
            r=json.loads(line)
            require(isinstance(r,dict) and set(r)=={"schema_version","record","string_index","kind","byte_offset","code"})
            require(r["schema_version"]==1 and r["string_index"]==1 and r["kind"]=="value" and r["code"] in CODES)
            idx,offset=r["record"],r["byte_offset"]
            require(type(idx) is int and 1<=idx<=len(positions) and type(offset) is int and 0<=offset<lengths[idx-1])
            require(len(findings)<MAX_FINDINGS)
            findings.append({"schema_version":1,"record":positions[idx-1],"column":1,"byte_offset":offset,"code":r["code"]})
        batch.clear()
        positions.clear()
        lengths.clear()
    for i,r in enumerate(rows,1):
        require(isinstance(r,dict))
        if r=={"kind":"null"}:
            continue
        require(set(r)=={"kind","value"} and r["kind"]=="text" and isinstance(r["value"],str))
        length=len(r["value"].encode("utf-8"))
        require(length<=MAX_TEXT)
        line=(json.dumps(r["value"],ensure_ascii=False)+"\n").encode("utf-8")
        if size+len(line)>65536:
            flush()
            size=0
        batch.append(line)
        positions.append(i)
        lengths.append(length)
        size+=len(line)
    flush()
    return findings

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--psql",type=Path,required=True,help="Trusted psql executable")
    parser.add_argument("--schema",required=True)
    sub=parser.add_subparsers(dest="command",required=True)
    d=sub.add_parser("discover")
    d.add_argument("--names",action="store_true")
    a=sub.add_parser("audit")
    a.add_argument("--table",required=True)
    a.add_argument("--column",required=True)
    a.add_argument("--binary",type=Path,required=True)
    args=parser.parse_args()
    try:
        result=discover(args.psql,args.schema,args.names) if args.command=="discover" else audit(args.psql,args.binary,args.schema,args.table,args.column)
        for row in result:
            print(json.dumps(row,ensure_ascii=True,separators=(",",":")))
        return int(args.command=="audit" and bool(result))
    except (InvalidSource,OSError,ValueError,TypeError,KeyError,subprocess.TimeoutExpired):
        print("PostgreSQL operation rejected; invalid or unsupported source, limit or engine failure",file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
