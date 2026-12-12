"""Independent, read-only verification of restricted SQLite copy migration."""
import argparse
from collections import Counter
from contextlib import closing
import hashlib
from itertools import zip_longest
import json
import os
from pathlib import Path
import re
import sqlite3
import struct
import sys
import tempfile
import time

MAX_DB=32*1024*1024
MAX_ENGINE=128*1024*1024
MAX_JSON=65536
MAX_ROWS=100000
MAX_COLUMNS=1024
MAX_TABLES=1024
HEX=re.compile(r'[0-9a-f]{64}',re.ASCII)
PLAN={'schema_version','kind','source_sha256','engine_sha256','table','column','digits','scanned','text_rows','changed','approval_sha256'}
RECEIPT={'schema_version','kind','approval_sha256','source_sha256','engine_sha256','output_sha256','source_written','copy_committed','changed'}
class VerificationError(Exception): pass

def require(ok):
    if not ok: raise VerificationError('verification failed or unsupported input')

def digest(data): return hashlib.sha256(data).hexdigest()
def canonical(value): return json.dumps(value,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(',',':')).encode('ascii')
def integer(n,lo,hi): return type(n) is int and lo<=n<=hi

def unique(items):
    result={}
    for k,v in items:
        require(k not in result)
        result[k]=v
    return result

def reject_constant(_): raise VerificationError('invalid JSON')

def bounded(path,limit):
    require(path.is_file())
    with path.open('rb') as f: raw=f.read(limit+1)
    require(0<len(raw)<=limit)
    return raw

def load(path):
    return json.loads(bounded(path,MAX_JSON).decode('utf-8',errors='strict'),object_pairs_hook=unique,parse_constant=reject_constant)

def engine_hash(path):
    require(path.is_file())
    h=hashlib.sha256(); size=0
    with path.open('rb') as f:
        while chunk:=f.read(65536):
            size+=len(chunk); require(size<=MAX_ENGINE); h.update(chunk)
    require(size>0)
    return h.hexdigest()

def snapshot(path):
    def sidecars(): return any(os.path.lexists(str(path)+s) for s in ('-wal','-shm','-journal'))
    require(not sidecars())
    raw=bounded(path,MAX_DB)
    require(not sidecars() and len(raw)>=100 and raw[:16]==b'SQLite format 3\0' and raw[18:20]==b'\1\1')
    return raw

def validate(plan,receipt,approval):
    require(type(plan) is dict and set(plan)==PLAN and type(receipt) is dict and set(receipt)==RECEIPT)
    require(type(plan['schema_version']) is int and plan['schema_version']==1 and type(receipt['schema_version']) is int and receipt['schema_version']==1)
    require(plan['kind']=='sqlite_copy_plan' and receipt['kind']=='sqlite_copy_receipt')
    for k in ('approval_sha256','source_sha256','engine_sha256'):
        require(type(plan[k]) is str and HEX.fullmatch(plan[k]) and receipt[k]==plan[k])
    require(type(receipt['output_sha256']) is str and HEX.fullmatch(receipt['output_sha256']))
    require(type(approval) is str and HEX.fullmatch(approval) and approval==plan['approval_sha256']==digest(canonical({k:v for k,v in plan.items() if k!='approval_sha256'})))
    require(receipt['source_written'] is False and receipt['copy_committed'] is True)
    require(integer(plan['scanned'],0,MAX_ROWS) and integer(plan['text_rows'],0,plan['scanned']) and integer(plan['changed'],0,plan['text_rows']) and type(receipt['changed']) is int and receipt['changed']==plan['changed'])
    for k in ('table','column'):
        require(type(plan[k]) is str and 0<len(plan[k].encode('utf-8'))<=4096 and '\0' not in plan[k])
    require(plan['digits'] in ('preserve','ascii','persian'))

def quote(s): return '"'+s.replace('"','""')+'"'

def normalize(s,digits):
    mapping={'ي':'ی','ى':'ی','ك':'ک'}
    if digits!='preserve':
        for i in range(10):
            result=str(i) if digits=='ascii' else chr(0x6f0+i)
            for start in (0x30,0x660,0x6f0): mapping[chr(start+i)]=result
    return s.translate(str.maketrans(mapping))

def encode_value(v):
    if v is None: return b'N'
    if type(v) is int: return b'I'+struct.pack('>q',v)
    if type(v) is float: return b'F'+struct.pack('>d',v)
    if type(v) is str: data=v.encode('utf-8'); tag=b'T'
    elif type(v) is bytes: data=v; tag=b'B'
    else: raise VerificationError('unsupported SQLite value')
    require(len(data)<=1024*1024)
    return tag+struct.pack('>I',len(data))+data

def row_hash(row):
    h=hashlib.sha256()
    for v in row: h.update(encode_value(v))
    return h.digest()

def connect(path,deadline):
    c=sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True)
    try:
        c.execute('PRAGMA query_only=ON')
        c.execute('PRAGMA trusted_schema=OFF')
        c.setlimit(sqlite3.SQLITE_LIMIT_LENGTH,1024*1024)
        c.setlimit(sqlite3.SQLITE_LIMIT_COLUMN,MAX_COLUMNS)
        c.set_progress_handler(lambda: int(time.monotonic()>deadline),1000)
        with closing(c.execute('PRAGMA integrity_check(1)')) as cursor:
            require(cursor.fetchall()==[('ok',)])
        with closing(c.execute('PRAGMA foreign_key_check')) as cursor:
            require(cursor.fetchone() is None)
        return c
    except BaseException:
        c.close(); raise

def compare(a,b,plan,deadline):
    schema='SELECT type,name,tbl_name,sql FROM main.sqlite_schema ORDER BY type COLLATE BINARY,name COLLATE BINARY LIMIT 8193'
    with closing(a.execute(schema)) as sa, closing(b.execute(schema)) as sb:
        for i,(left,right) in enumerate(zip_longest(sa,sb),1):
            require(i<=8192 and left is not None and left==right and left[0]!='trigger' and time.monotonic()<deadline)
    for pragma in ('user_version','application_id','encoding'):
        require(a.execute('PRAGMA '+pragma).fetchone()==b.execute('PRAGMA '+pragma).fetchone())
    listing="SELECT name,type,ncol,wr FROM pragma_table_list WHERE schema='main' AND name<>'sqlite_schema' ORDER BY name COLLATE BINARY LIMIT 1025"
    tables=a.execute(listing).fetchall()
    require(tables==b.execute(listing).fetchall() and len(tables)<=MAX_TABLES and any(t[0]==plan['table'] and t[1]=='table' for t in tables))
    total=0; changed=0; text_rows=0; target_rows=0; seen={}; text_budget=0
    for table,kind,ncol,wr in tables:
        require(time.monotonic()<deadline and kind in ('table','view') and 0<ncol<=MAX_COLUMNS)
        if kind=='view': continue
        require(not table.startswith('sqlite_') or table=='sqlite_sequence')
        columns=a.execute("SELECT name,pk,hidden FROM pragma_table_xinfo(?,'main') ORDER BY cid",(table,)).fetchall()
        require(len(columns)==ncol and all(r[2]==0 for r in columns))
        names=[r[0] for r in columns]
        target=table==plan['table']
        if target:
            require(not wr and plan['column'] in names and columns[names.index(plan['column'])][1]==0)
            index=names.index(plan['column'])+1
        alias=next((x for x in ('rowid','_rowid_','oid') if x not in {n.lower() for n in names}),None)
        require(wr or alias is not None)
        base='SELECT '+','.join(quote(n) for n in names)+' FROM main.'+quote(table)
        sql=base if wr else 'SELECT '+quote(alias)+','+','.join(quote(n) for n in names)+' FROM main.'+quote(table)+' ORDER BY '+quote(alias)
        sql+=' LIMIT '+str(MAX_ROWS-total+1)
        if wr:
            left=Counter(); right=Counter()
            for c,counter in ((a,left),(b,right)):
                n=0
                with closing(c.execute(sql)) as cursor:
                    for row in cursor:
                        n+=1; require(n<=MAX_ROWS-total and time.monotonic()<deadline); counter[row_hash(row)]+=1
            require(left==right); total+=sum(left.values()); continue
        with closing(a.execute(sql)) as left_rows, closing(b.execute(sql)) as right_rows:
            for old,new in zip_longest(left_rows,right_rows):
                total+=1; require(total<=MAX_ROWS and time.monotonic()<deadline and old is not None and new is not None)
                if target:
                    target_rows+=1
                    if type(old[index]) is str:
                        text_rows+=1
                        require(len(old[index].encode('utf-8'))<=256*1024)
                        proposed=normalize(old[index],plan['digits'])
                        text_budget+=len(old[index].encode('utf-8'))+len(proposed.encode('utf-8'))
                        require(text_budget<=16*1024*1024)
                        require(seen.setdefault(proposed,old[index])==old[index])
                        changed+=int(proposed!=old[index])
                        expected=old[:index]+(proposed,)+old[index+1:]
                    else: expected=old
                else: expected=old
                require(row_hash(expected)==row_hash(new))
    require((target_rows,text_rows,changed)==(plan['scanned'],plan['text_rows'],plan['changed']))
    return total,len([t for t in tables if t[1]=='table'])

def verify(source,output,binary,plan,receipt,approval):
    validate(plan,receipt,approval)
    source,output=source.resolve(strict=True),output.resolve(strict=True)
    require(not source.samefile(output))
    raw=snapshot(source); new=snapshot(output)
    require(digest(raw)==plan['source_sha256'] and digest(new)==receipt['output_sha256'] and engine_hash(binary)==plan['engine_sha256'])
    deadline=time.monotonic()+30
    with tempfile.TemporaryDirectory(prefix='fi-verify-') as tmp:
        a=Path(tmp)/'original.db'; b=Path(tmp)/'normalized.db'
        a.write_bytes(raw); b.write_bytes(new)
        with closing(connect(a,deadline)) as ca, closing(connect(b,deadline)) as cb:
            rows,tables=compare(ca,cb,plan,deadline)
    require(digest(snapshot(source))==plan['source_sha256'] and digest(snapshot(output))==receipt['output_sha256'] and engine_hash(binary)==plan['engine_sha256'])
    return {'schema_version':1,'kind':'sqlite_copy_verification','approval_sha256':approval,'source_sha256':plan['source_sha256'],'output_sha256':receipt['output_sha256'],'engine_sha256':plan['engine_sha256'],'tables_verified':tables,'rows_verified':rows,'changed':plan['changed'],'schema_verified':True,'integrity_verified':True,'foreign_keys_verified':True,'expected_values_verified':True,'source_written':False,'output_written':False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source','output','binary','plan','receipt'): p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--approve',required=True)
    a=p.parse_args()
    try:
        report=verify(a.source,a.output,a.binary,load(a.plan),load(a.receipt),a.approve)
        print(canonical(report).decode('ascii')); return 0
    except (VerificationError,OSError,ValueError,TypeError,KeyError,RecursionError,sqlite3.Error,OverflowError):
        print('Verification rejected; retain the original database and do not deploy this copy.',file=sys.stderr); return 2

if __name__=='__main__': sys.exit(main())
