"""Linux-only synthetic resource and local API load checks; no external traffic."""
import argparse
import concurrent.futures
from collections import Counter
import hashlib
import http.client
import json
import os
from pathlib import Path
import platform
import re
import secrets
import selectors
import statistics
import subprocess
import tempfile
import time

def require(ok, message):
    if not ok:
        raise AssertionError(message)

def memory(binary, root):
    report=[]
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        for n in (100_000,1_000_000,5_000_000):
            source=tmp/'source.csv'
            line=b'001,clean,120\n'
            with source.open('wb') as stream:
                for _ in range(n//10_000):stream.write(line*10_000)
            samples=[]
            for _ in range(3):
                metric=tmp/'rss.txt'
                with source.open('rb') as stdin:
                    start=time.monotonic()
                    p=subprocess.run(['/usr/bin/time','-q','-f','%M','-o',str(metric),str(binary),'audit-csv','--schema','id,text,toman'],stdin=stdin,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=90,check=False)
                    elapsed=time.monotonic()-start
                require(p.returncode==0 and p.stdout==b'', 'clean audit failed')
                rss=int(metric.read_text().strip())
                require(rss>0,'missing RSS measurement')
                samples.append({'seconds':round(elapsed,6),'peak_rss_kib':rss})
            report.append({'workload':'typed_clean_csv','rows':n,'bytes':source.stat().st_size,'samples':samples,'median_seconds':round(statistics.median(s['seconds'] for s in samples),6),'max_peak_rss_kib':max(s['peak_rss_kib'] for s in samples)})
    return report

def rss(pid):
    fields={}
    for line in Path(f'/proc/{pid}/status').read_text().splitlines():
        if line.startswith(('VmRSS:','VmHWM:')):
            key,value=line.split(':',1)
            fields[key]=int(value.split()[0])
    require(set(fields)=={'VmRSS','VmHWM'},'missing service memory metrics')
    return fields

def api_load(binary,root,requests_per_worker=100):
    require(1<=requests_per_worker<=4000,'invalid request count')
    token=secrets.token_urlsafe(32)
    env=dict(os.environ,FI_API_TOKEN=token)
    proc=subprocess.Popen([os.sys.executable,str(root/'scripts'/'fi_api.py'),'--binary',str(binary),'--port','0'],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,env=env)
    try:
        with selectors.DefaultSelector() as sel:
            sel.register(proc.stderr,selectors.EVENT_READ)
            require(bool(sel.select(timeout=15)),'API readiness deadline')
            match=re.fullmatch(rb'Local API: http://127\.0\.0\.1:([0-9]+)\r?\n',proc.stderr.readline())
            require(match is not None,'API startup failed')
        port=int(match[1])
        def request(i):
            case=i%4
            operation,body,status=(('audit_text',{'source':'علي-private'},200),('audit_csv',{'source':'001,1.25\n','policies':['id','toman']},200),('candidates_csv',{'source':'علي,۰۰۱\nعلی,001\nعلی,1\n','columns':[1,2]},200),('audit_text',{'source':'private','path':'invalid'},422))[case]
            raw=json.dumps(body).encode()
            conn=http.client.HTTPConnection('127.0.0.1',port,timeout=20)
            start=time.monotonic()
            try:
                conn.request('POST','/v1/'+operation,raw,headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
                res=conn.getresponse()
                payload=res.read(1024*1024+1)
                elapsed=time.monotonic()-start
                require(len(payload)<=1024*1024 and res.status==status,'unexpected API status or output limit')
                require(res.getheader('Cache-Control')=='no-store' and b'private' not in payload,'privacy regression')
                result=json.loads(payload)
                if case==3:require(set(result)=={'error'},'invalid error contract')
                else:
                    require(result['read_only'] is True and result['exit_code']==1,'invalid success contract')
                    if case==2:require(result['groups']==[[1,2]],'incorrect candidates')
                    else:require(len(result['findings'])==1 and result['findings'][0]['code']==('unicode.arabic-letter' if case==0 else 'schema.money'),'incorrect finding')
                return elapsed,status
            finally:conn.close()
        request(0)
        time.sleep(.1)
        before=rss(proc.pid)
        start=time.monotonic()
        def worker(w):
            results=[]
            for i in range(requests_per_worker):
                try:results.append(request(i+w*requests_per_worker))
                except (OSError,http.client.HTTPException) as exc:results.append((None,type(exc).__name__))
            return results
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            results=[x for batch in pool.map(worker,range(3)) for x in batch]
        duration=time.monotonic()-start
        time.sleep(.2)
        after=rss(proc.pid)
        latencies=sorted(x[0] for x in results if x[0] is not None)
        require(bool(latencies),"no successful HTTP responses")
        failures=Counter(s for t,s in results if t is None)
        return {'workers':3,'requests':len(results),'http_200':sum(s==200 for _,s in results),'expected_http_422':sum(s==422 for _,s in results),'unexpected_failures':sum(failures.values()),'transport_errors':dict(failures),'seconds':round(duration,6),'requests_per_second':round(len(results)/duration,2),'verified_responses_per_second':round(len(latencies)/duration,2),'median_latency_ms':round(statistics.median(latencies)*1000,3),'p95_latency_ms':round(latencies[(95*len(latencies)+99)//100-1]*1000,3),'service_rss_before_kib':before['VmRSS'],'service_rss_after_kib':after['VmRSS'],'service_peak_rss_kib':after['VmHWM']}
    finally:
        proc.terminate()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=5)
        proc.stderr.close()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--binary',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--requests-per-worker',type=int,default=100)
    a=p.parse_args()
    root=Path(__file__).resolve().parents[1]
    binary=a.binary.resolve(strict=True)
    require(platform.system()=='Linux' and Path('/usr/bin/time').is_file(),'Linux with GNU time required')
    report={'schema_version':1,'synthetic_only':True,'os':platform.system(),'architecture':platform.machine(),'python':platform.python_version(),'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'cli_memory':memory(binary,root),'api_load':api_load(binary,root,a.requests_per_worker)}
    with a.output.open('x',encoding='utf-8') as stream:json.dump(report,stream,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps(report,indent=2))
    if report['api_load']['unexpected_failures']:raise SystemExit(1)

if __name__=='__main__':main()
