"""Read-only MySQL 8.4 discovery and bounded text audit using trusted local clients."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from db_audit import MAX_ROWS, MAX_TEXT, InvalidSource, require, client, audit_rows, column_report, bounded, normalization_preview

MAX_TABLES=1024
SYSTEM_SCHEMAS={"mysql","sys","performance_schema","information_schema"}

def identifier(value):
    require(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}",value) is not None)
    return "\x60"+value+"\x60"

def schema_identifier(schema):
    require(schema.lower() not in SYSTEM_SCHEMAS)
    return identifier(schema)

def query(mysql, defaults, sql):
    defaults=Path(defaults).resolve(strict=True)
    require(defaults.is_file())
    # defaults-file must be the first option. It is an explicitly trusted client file.
    args=[client(mysql),"--defaults-file="+str(defaults),"--no-login-paths",
          "--batch","--raw","--skip-column-names","--silent","--binary-mode",
          "--local-infile=0","--default-character-set=utf8mb4","--connect-timeout=5"]
    body=("SET SESSION max_execution_time=10000;\n"
          "SET SESSION innodb_lock_wait_timeout=3;\n"
          "SET SESSION lock_wait_timeout=3;\n"
          "SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;\n"
          "START TRANSACTION READ ONLY;\n"+sql+"\nROLLBACK;\n").encode("utf-8")
    proc=bounded(args,input=body,max_output=32*1024*1024,timeout=20)
    require(proc.returncode==0 and len(proc.stdout)<=32*1024*1024)
    return [json.loads(line.decode("utf-8",errors="strict")) for line in proc.stdout.split(b"\n") if line]

def discover(mysql,defaults,schema,names=False):
    schema_identifier(schema)
    rows=query(mysql,defaults,f"""
SELECT JSON_OBJECT('name',t.TABLE_NAME,'columns',COUNT(c.COLUMN_NAME))
FROM information_schema.TABLES t
LEFT JOIN information_schema.COLUMNS c ON BINARY c.TABLE_SCHEMA=BINARY t.TABLE_SCHEMA AND BINARY c.TABLE_NAME=BINARY t.TABLE_NAME
WHERE BINARY t.TABLE_SCHEMA=BINARY '{schema}' AND t.TABLE_TYPE='BASE TABLE' AND t.ENGINE='InnoDB'
GROUP BY t.TABLE_NAME ORDER BY BINARY t.TABLE_NAME LIMIT {MAX_TABLES+1};""")
    require(len(rows)<=MAX_TABLES)
    result=[]
    for i,r in enumerate(rows):
        require(isinstance(r,dict) and set(r)=={"name","columns"} and isinstance(r["name"],str)
                and type(r["columns"]) is int and 0<=r["columns"]<=1017)
        result.append({"schema_version":1,"table":i+1,"columns":r["columns"],
                       **({"name":r["name"]} if names else {})})
    return result

def columns(mysql,defaults,schema,table,names=False):
    schema_identifier(schema)
    identifier(table)
    rows=query(mysql,defaults,f"""
SELECT JSON_OBJECT('name',c.COLUMN_NAME,'ordinal',c.ORDINAL_POSITION,
 'auditable',IF(c.DATA_TYPE IN ('varchar','tinytext','text','mediumtext','longtext')
 AND c.CHARACTER_SET_NAME='utf8mb4' AND c.EXTRA NOT LIKE '%GENERATED%',1,0))
FROM information_schema.TABLES t JOIN information_schema.COLUMNS c
ON BINARY c.TABLE_SCHEMA=BINARY t.TABLE_SCHEMA AND BINARY c.TABLE_NAME=BINARY t.TABLE_NAME
WHERE BINARY t.TABLE_SCHEMA=BINARY '{schema}' AND BINARY t.TABLE_NAME=BINARY '{table}'
AND t.TABLE_TYPE='BASE TABLE' AND t.ENGINE='InnoDB'
AND FIND_IN_SET('select',c.PRIVILEGES)>0
ORDER BY c.ORDINAL_POSITION LIMIT 1018;""")
    return column_report(rows,1017,names)

def text_rows(mysql,defaults,schema,table,column):
    s=schema_identifier(schema)
    t,c=map(identifier,(table,column))
    # Separate metadata transaction; requires a trusted static schema without concurrent DDL.
    meta=query(mysql,defaults,f"""
SELECT JSON_OBJECT('allowed',COUNT(*))
FROM information_schema.TABLES t JOIN information_schema.COLUMNS c
ON BINARY c.TABLE_SCHEMA=BINARY t.TABLE_SCHEMA AND BINARY c.TABLE_NAME=BINARY t.TABLE_NAME
WHERE BINARY t.TABLE_SCHEMA=BINARY '{schema}' AND BINARY t.TABLE_NAME=BINARY '{table}'
AND BINARY c.COLUMN_NAME=BINARY '{column}' AND t.TABLE_TYPE='BASE TABLE' AND t.ENGINE='InnoDB'
AND c.DATA_TYPE IN ('varchar','tinytext','text','mediumtext','longtext')
AND c.CHARACTER_SET_NAME='utf8mb4' AND c.EXTRA NOT LIKE '%GENERATED%';""")
    require(meta==[{"allowed":1}])
    rows=query(mysql,defaults,f"""
SELECT CASE WHEN {c} IS NULL THEN JSON_OBJECT('kind','null')
WHEN OCTET_LENGTH({c})>{MAX_TEXT} THEN JSON_OBJECT('kind','oversize')
ELSE JSON_OBJECT('kind','text','value',{c}) END
FROM {s}.{t} LIMIT {MAX_ROWS+1};""")
    return rows

def audit(mysql,defaults,binary,schema,table,column):
    return audit_rows(text_rows(mysql,defaults,schema,table,column),binary)

def preview(mysql,defaults,schema,table,column,digits):
    return normalization_preview(text_rows(mysql,defaults,schema,table,column),digits)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mysql",type=Path,required=True)
    parser.add_argument("--defaults",type=Path,required=True,help="Trusted protected MySQL client configuration")
    parser.add_argument("--schema",required=True)
    sub=parser.add_subparsers(dest="command",required=True)
    d=sub.add_parser("discover")
    d.add_argument("--names",action="store_true")
    c=sub.add_parser("columns")
    c.add_argument("--table",required=True)
    c.add_argument("--names",action="store_true")
    a=sub.add_parser("audit")
    a.add_argument("--table",required=True)
    a.add_argument("--column",required=True)
    a.add_argument("--binary",type=Path,required=True)
    p=sub.add_parser("preview")
    p.add_argument("--table",required=True)
    p.add_argument("--column",required=True)
    p.add_argument("--digits",required=True,choices=("preserve","ascii","persian"))
    args=parser.parse_args()
    try:
        if args.command=="preview":
            report=preview(args.mysql,args.defaults,args.schema,args.table,args.column,args.digits)
            print(json.dumps(report,ensure_ascii=True,separators=(",",":")))
            return int(report["changed"]>0 or report["collision_groups"]>0)
        if args.command!="columns":
            result=discover(args.mysql,args.defaults,args.schema,args.names) if args.command=="discover" else audit(args.mysql,args.defaults,args.binary,args.schema,args.table,args.column)
        if args.command=="columns":
            result=columns(args.mysql,args.defaults,args.schema,args.table,args.names)
        for row in result:
            print(json.dumps(row,ensure_ascii=True,separators=(",",":")))
        return int(args.command=="audit" and bool(result))
    except (InvalidSource,OSError,ValueError,TypeError,KeyError,subprocess.TimeoutExpired):
        print("MySQL operation rejected; invalid or unsupported source, limit or engine failure",file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
