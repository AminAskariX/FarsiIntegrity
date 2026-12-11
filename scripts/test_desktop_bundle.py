"""Smoke-test the extracted portable bundle using its real HTTP/Rust process."""
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path, PurePosixPath
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
import zipfile

def check(archive):
    expected=archive.with_suffix('.zip.sha256').read_text(encoding='ascii').split()
    if expected!=[hashlib.sha256(archive.read_bytes()).hexdigest(),archive.name]:
        raise AssertionError('archive checksum mismatch')
    with tempfile.TemporaryDirectory(prefix='fi desktop ') as tmp:
        root=Path(tmp)
        with zipfile.ZipFile(archive) as z:
            names=z.namelist()
            assert len(names)==len(set(names)) and z.testzip() is None
            for name in names:
                p=PurePosixPath(name)
                assert not p.is_absolute() and '..' not in p.parts and '\\' not in name
            z.extractall(root)
        binary=root/('farsiintegrity.exe' if os.name=='nt' else 'farsiintegrity')
        if os.name!='nt':binary.chmod(0o755)
        proc=subprocess.Popen([sys.executable,str(root/'scripts'/'desktop.py'),'--no-browser'],
                              cwd=root,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding='utf-8')
        lines=queue.Queue()
        def read():
            for line in proc.stdout:lines.put(line.strip())
            lines.put(None)
        thread=threading.Thread(target=read,daemon=True)
        thread.start()
        try:
            # Cold Python/interpreter startup on macOS runners can take longer.
            # Keep one finite startup deadline; never print the credential.
            deadline=time.monotonic()+60
            def ready_line():
                try:
                    line=lines.get(timeout=max(0.01,deadline-time.monotonic()))
                except queue.Empty:
                    raise AssertionError(f'launcher readiness deadline exceeded (exit={proc.poll()})') from None
                if line is None:
                    raise AssertionError(f'launcher closed stdout before readiness (exit={proc.poll()})')
                return line
            address=ready_line()
            credential=ready_line()
            match=re.fullmatch(r'Studio: http://127\.0\.0\.1:([0-9]+)',address or '')
            assert match is not None
            token_match=re.fullmatch(r'Studio session token \(keep private\): ([A-Za-z0-9_-]{32,128})',credential or '')
            assert token_match is not None
            port=int(match.group(1))
            token=token_match.group(1)
            def request(method,path,body=None,headers=None):
                connection=http.client.HTTPConnection('127.0.0.1',port,timeout=20)
                try:
                    connection.request(method,path,body,headers or {})
                    response=connection.getresponse()
                    return response.status,response.read()
                finally:connection.close()
            status,html=request('GET','/')
            assert status==200 and b'/assets/' in html
            assert request('GET','/api/session')[0]==401
            status,body=request('GET','/api/session',headers={'X-FarsiIntegrity-Session':token})
            assert status==200 and json.loads(body)['authenticated']
            headers={'Origin':f'http://127.0.0.1:{port}','X-FarsiIntegrity-Local':'1','X-FarsiIntegrity-Session':token,'Content-Type':'application/octet-stream'}
            status,body=request('POST','/api/audit/text','علي-private'.encode(),headers)
            assert status==200
            report=json.loads(body)
            assert report['exit']==1 and 'unicode.arabic-letter' in report['report'] and 'private' not in report['report']
            print('Verified extracted desktop bundle: SHA-256, authenticated HTTP and real Rust audit.')
        finally:
            proc.terminate()
            try:proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
            thread.join(2)
            proc.stdout.close()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    check(parser.parse_args().archive)
