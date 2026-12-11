"""Measured release-engine workload checks using synthetic data only."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import statistics
import sys
import time
from bounded_process import run_bounded

def workloads():
    # 1M streaming rows, 100K bounded entity rows, and sparse findings.
    n=1_000_000
    yield ('csv_clean_million',['audit-csv','--schema','id,text,toman'],b'001,clean,120\n'*n,n,0,0)
    n=100_000
    clean='{"name":"علی","id":"۰۰۱"}\n'.encode()
    dirty='{"name":"علي","id":"۰۰۱"}\n'.encode()
    yield ('jsonl_sparse_findings',['audit-jsonl'],(dirty+clean*99)*(n//100),n,1,n//100)
    data=''.join(f'{i:06d},علي\n{i:06d},علی\n' for i in range(n//2)).encode()
    yield ('composite_pairs',['candidates-csv','--columns','1,2'],data,n,1,n//2)

def validate(name,raw,status,expected_status,expected_rows):
    if status!=expected_status:
        raise AssertionError('unexpected engine exit')
    lines=raw.splitlines()
    if len(lines)!=expected_rows:
        raise AssertionError('unexpected report row count')
    for i,line in enumerate(lines,1):
        row=json.loads(line)
        if name=='jsonl_sparse_findings':
            expected={'schema_version':1,'record':(i-1)*100+1,'string_index':2,'kind':'value','byte_offset':4,'code':'unicode.arabic-letter'}
        else:
            expected={'schema_version':1,'columns':[1,2],'group':i,'records':[2*i-1,2*i]}
        if row!=expected:
            raise AssertionError('unexpected report coordinates')

def benchmark(binary,repeats):
    binary=Path(binary).absolute()
    if not binary.is_file() or not 1<=repeats<=5:
        raise ValueError('invalid benchmark configuration')
    version=run_bounded([str(binary),'--version'],input=b'',max_output=256,timeout=10)
    if version.returncode!=0:raise AssertionError('version check failed')
    result={'schema_version':1,'synthetic_only':True,'engine_version':version.stdout.decode('utf-8').strip(),
            'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),
            'os':platform.system(),'architecture':platform.machine(),'python':platform.python_version(),
            'repetitions':repeats,'workloads':[]}
    for name,args,data,rows,expected_status,expected_count in workloads():
        samples=[]
        output_bytes=0
        for _ in range(repeats):
            start=time.perf_counter()
            measured=run_bounded([str(binary),*args],input=data,max_output=16*1024*1024,timeout=90)
            elapsed=time.perf_counter()-start
            validate(name,measured.stdout,measured.returncode,expected_status,expected_count)
            samples.append(elapsed)
            output_bytes=len(measured.stdout)
        median=statistics.median(samples)
        result['workloads'].append({'name':name,'input_rows':rows,'input_bytes':len(data),
             'output_rows':expected_count,'output_bytes':output_bytes,'seconds_samples':[round(s,6) for s in samples],
             'median_seconds':round(median,6),'rows_per_second':round(rows/median,2),
             'correctness_verified':True})
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--binary',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--repeats',type=int,default=3)
    a=p.parse_args()
    report=benchmark(a.binary,a.repeats)
    with a.output.open('x',encoding='utf-8') as stream:
        json.dump(report,stream,indent=2,allow_nan=False)
        stream.write('\n')
    print(json.dumps(report,ensure_ascii=True,allow_nan=False))
