import io
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock
from fi_mcp import Session,serve,PROTOCOL
from fi_sdk import Client,AuditResult,Finding
from fi_service import MAX_REQUEST

def req(method,params=None,id=1):
    r={'jsonrpc':'2.0','method':method,'params':params or {}}
    if id is not None:r['id']=id
    return r

INIT=req('initialize',{'protocolVersion':PROTOCOL,'capabilities':{},'clientInfo':{'name':'test','version':'1'}})
READY=req('notifications/initialized',id=None)

class ContractTests(unittest.TestCase):
    def setUp(self):
        self.client=Mock(spec=Client)
        self.session=Session(self.client)
    def ready(self):
        self.assertEqual(self.session.handle(INIT)['result']['protocolVersion'],PROTOCOL)
        self.assertIsNone(self.session.handle(READY))
    def test_handshake_and_tools(self):
        self.assertIn('error',self.session.handle(req('tools/list')))
        self.ready()
        result=self.session.handle(req('tools/list'))['result']['tools']
        self.assertEqual(len(result),4)
        self.assertTrue(all(t['annotations']['readOnlyHint'] for t in result))
        self.assertIn('error',self.session.handle(INIT))
    def test_no_notification_execution(self):
        self.ready()
        self.assertIsNone(self.session.handle(req('tools/call',{'name':'audit_text','arguments':{'source':'private'}},id=None)))
        self.client.audit_text.assert_not_called()
    def test_rejected_operation_and_arguments(self):
        self.ready()
        self.assertIn('error',self.session.handle(req('tools/call',{'name':'migrate'})))
        r=self.session.handle(req('tools/call',{'name':'audit_text','arguments':{'source':'private','path':'file'}}))
        self.assertTrue(r['result']['isError'])
        self.assertNotIn('private',json.dumps(r))
        self.client.audit_text.assert_not_called()
    def test_framing_and_duplicate_keys(self):
        raw=b'{"jsonrpc":"2.0","method":"ping","method":"initialize"}\n'+(json.dumps(req('ping'))+'\n').encode()
        out=io.BytesIO()
        self.assertEqual(serve(self.client,io.BytesIO(raw),out),0)
        rows=[json.loads(l) for l in out.getvalue().splitlines()]
        self.assertEqual(rows[0]['error']['code'],-32700)
        self.assertEqual(rows[1]['result'],{})
        out=io.BytesIO()
        self.assertEqual(serve(self.client,io.BytesIO(b'x'*(MAX_REQUEST+2)),out),2)
        self.assertEqual(json.loads(out.getvalue())['error']['code'],-32600)
    def test_mock_success(self):
        self.ready()
        self.client.audit_text.return_value=AuditResult(1,(Finding('unicode.arabic-letter',1,4),))
        r=self.session.handle(req('tools/call',{'name':'audit_text','arguments':{'source':'علي-private'}}))
        self.assertFalse(r['result']['isError'])
        self.assertNotIn('private',json.dumps(r))

class RealEngineTests(unittest.TestCase):
    def test_stdio_real_rust(self):
        binary=Path(__file__).resolve().parents[1]/'target'/'debug'/('farsiintegrity.exe' if os.name=='nt' else 'farsiintegrity')
        messages=[INIT,READY,req('tools/list',id=2),
                  req('tools/call',{'name':'audit_csv','arguments':{'source':'علي,1.25\n','policies':['text','toman']}},id=3),
                  req('tools/call',{'name':'candidates_csv','arguments':{'source':'علي,۰۰۱\nعلی,001\nعلی,1\n','columns':[1,2]}},id=4)]
        raw=''.join(json.dumps(m)+'\n' for m in messages).encode()
        proc=subprocess.run([sys.executable,str(Path(__file__).with_name('fi_mcp.py')),'--binary',str(binary)],input=raw,capture_output=True,timeout=45)
        self.assertEqual(proc.returncode,0)
        self.assertEqual(proc.stderr,b'')
        rows=[json.loads(l) for l in proc.stdout.splitlines()]
        self.assertEqual([r['id'] for r in rows],[1,2,3,4])
        self.assertFalse(rows[2]['result']['isError'])
        findings=json.loads(rows[2]['result']['content'][0]['text'])['findings']
        self.assertEqual([r['code'] for r in findings],['unicode.arabic-letter','schema.money'])
        self.assertEqual(json.loads(rows[3]['result']['content'][0]['text'])['groups'],[[1,2]])

if __name__=='__main__':unittest.main(verbosity=2)
