import http.client
import json
import os
from pathlib import Path
import socket
import threading
import time
import unittest
from unittest.mock import Mock,patch
from fi_api import make_server
from fi_sdk import Client, AuditResult, Finding
from fi_service import MAX_REQUEST

TOKEN='test_fixture_'+'a'*32

class APIBase:
    def setup_server(self,client):
        self.server=make_server(0,client,TOKEN)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.addCleanup(self.stop_server)
    def stop_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(2)
    def request(self,path,body=None,headers=None,method='POST'):
        h={'Authorization':'Bearer '+TOKEN,'Content-Type':'application/json'}
        h.update(headers or {})
        c=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=20)
        try:
            c.request(method,path,body,headers=h)
            r=c.getresponse()
            raw=r.read()
            self.assertEqual(r.getheader('Cache-Control'),'no-store')
            self.assertIsNone(r.getheader('Access-Control-Allow-Origin'))
            return r.status,json.loads(raw)
        finally:c.close()

class ContractTests(APIBase,unittest.TestCase):
    def setUp(self):
        self.client=Mock(spec=Client)
        self.client.audit_text.return_value=AuditResult(1,(Finding('unicode.arabic-letter',1,4),))
        self.setup_server(self.client)
    def test_auth_and_host_and_origin(self):
        for headers,status in [({'Authorization':'Bearer wrong'},401),({'Host':'attacker.test'},403),({'Origin':'https://remote.test'},403)]:
            self.assertEqual(self.request('/v1/audit_text',b'{"source":"private"}',headers)[0],status)
        self.client.audit_text.assert_not_called()
    def test_health_and_unknown_operation(self):
        self.assertEqual(self.request('/v1/health',method='GET')[0],200)
        self.assertEqual(self.request('/v1/migrate',b'{}')[0],404)
        self.assertEqual(self.request('/v1/audit_text?x=1',b'{}')[0],404)
        self.client.audit_text.assert_not_called()
    def test_invalid_json_and_fields(self):
        for raw,code in [(b'{"source":"a","source":"b"}',400),(b'[]',400),(b'\xff',400),(b'{"source":"a","path":"private"}',422),(b'{"source":123}',422),(b'{"source":"\\ud800"}',422)]:
            self.assertEqual(self.request('/v1/audit_text',raw)[0],code)
        self.client.audit_text.assert_not_called()
    def test_size_and_encoding(self):
        self.assertEqual(self.request('/v1/audit_text',b'',{'Content-Length':str(MAX_REQUEST+1)})[0],413)
        for h in [{'Content-Encoding':'gzip'},{'Content-Type':'text/plain'},{'Transfer-Encoding':'chunked'},{'Expect':'100-continue'}]:
            self.assertEqual(self.request('/v1/audit_text',b'{}',h)[0],415)
        self.client.audit_text.assert_not_called()
    def test_success_no_raw_content(self):
        status,result=self.request('/v1/audit_text',json.dumps({'source':'علي-private'}).encode())
        self.assertEqual(status,200)
        self.assertEqual(result['exit_code'],1)
        self.assertTrue(result['read_only'])
        self.assertNotIn('private',json.dumps(result))
        self.client.audit_text.assert_called_once_with('علي-private'.encode())
    def test_weak_token_rejected(self):
        with self.assertRaises(ValueError):make_server(0,self.client,'short')
    def test_trickle_header_deadline_and_recovery(self):
        with patch('fi_api.MAX_HEADER_TIME',.25):
            with socket.create_connection(('127.0.0.1',self.server.server_port),timeout=2) as slow:
                slow.sendall(b'GET /v1/health HTTP/1.1\r\nHost: ')
                for _ in range(10):
                    time.sleep(.06)
                    try:slow.sendall(b'x')
                    except OSError:break
                try:self.assertEqual(slow.recv(1),b'')
                except (ConnectionResetError,ConnectionAbortedError):pass
        self.assertEqual(self.request('/v1/health',method='GET')[0],200)

class RealEngineTests(APIBase,unittest.TestCase):
    def setUp(self):
        binary=Path(__file__).resolve().parents[1]/'target'/'debug'/('farsiintegrity.exe' if os.name=='nt' else 'farsiintegrity')
        self.setup_server(Client(binary))
    def test_actual_rust_http_audits(self):
        for operation,payload,code in [('audit_text',{'source':'علي-private'},'unicode.arabic-letter'),('audit_csv',{'source':'1.25\n','policies':['toman']},'schema.money'),('audit_jsonl',{'source':'{"ك":"ok"}\n'},'unicode.arabic-letter')]:
            status,r=self.request('/v1/'+operation,json.dumps(payload).encode())
            self.assertEqual(status,200)
            self.assertEqual(r['findings'][0]['code'],code)
            self.assertNotIn('private',json.dumps(r))
            self.assertEqual(r['exit_code'],1)
        self.assertEqual(self.request('/v1/audit_text',b'{"source":"clean"}')[1]['exit_code'],0)
        self.assertEqual(self.request('/v1/audit_jsonl',b'{"source":"bad json"}')[0],422)
    def test_actual_candidate_groups(self):
        status,r=self.request('/v1/candidates_csv',json.dumps({'source':'علي,۰۰۱\nعلی,001\nعلی,1\n','columns':[1,2]}).encode())
        self.assertEqual(status,200)
        self.assertEqual(r['groups'],[[1,2]])

if __name__=='__main__':unittest.main(verbosity=2)
