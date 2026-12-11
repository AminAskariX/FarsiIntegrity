"""Registry and HTTP boundary tests, plus a shared real DB fixture assertion."""
import http.client
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from db_audit import InvalidSource
from studio_sources import SourceRegistry
from studio_bridge import make_server

TOKEN='fixture_'+'a'*32

def request(server,body,token=TOKEN):
    c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=60)
    try:
        headers={'Origin':f'http://127.0.0.1:{server.server_port}','X-FarsiIntegrity-Local':'1','Content-Type':'application/json'}
        if token is not None:headers['X-FarsiIntegrity-Session']=token
        c.request('POST','/api/sources',json.dumps(body).encode(),headers)
        r=c.getresponse()
        return r.status,json.loads(r.read())
    finally:c.close()

def fixture_http(test,profile_path,binary):
    with tempfile.TemporaryDirectory() as tmp:
        dist=Path(tmp)
        (dist/'index.html').write_text('fixture',encoding='utf-8')
        with make_server(0,binary,dist,TOKEN,[profile_path]) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                def run(body):
                    status,result=request(server,body)
                    test.assertEqual(status,200)
                    test.assertTrue(result['read_only'])
                    return result
                result=run({'operation':'list'})
                test.assertEqual(len(result['profiles']),1)
                test.assertEqual(set(result['profiles'][0]),{'id','engine'})
                tables=run({'operation':'discover','profile':1})['tables']
                test.assertTrue(any(t['name']=='customers' for t in tables))
                cols=run({'operation':'columns','profile':1,'table':'customers'})['columns']
                test.assertEqual([(c['name'],c['auditable']) for c in cols],[('id',False),('name',True)])
                audit=run({'operation':'audit','profile':1,'table':'customers','column':'name'})
                test.assertEqual(audit['exit'],1)
                test.assertIn('unicode.arabic-letter',audit['report'])
                test.assertNotIn('private',audit['report'])
                test.assertEqual(request(server,{'operation':'audit','profile':1,'table':'customers','column':'id'})[0],422)
                test.assertEqual(request(server,{'operation':'list'},None)[0],401)
            finally:
                server.shutdown()
                thread.join(2)

class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/'profile.json'
        self.path.write_text(json.dumps({'version':1,'engine':'postgres','client':sys.executable,'schema':'fixture'}),encoding='utf-8')
        self.registry=SourceRegistry([self.path])
    def test_strict_profile_selection(self):
        def dispatch(body):return self.registry.dispatch(json.dumps(body).encode(),sys.executable)
        self.assertEqual(dispatch({'operation':'list'})['profiles'],[{'id':1,'engine':'postgres'}])
        with patch('source_profile.pg.discover',return_value=[{'schema_version':1,'table':1,'name':'customers','columns':2},{'schema_version':1,'table':2,'name':'نام','columns':1}]) as discover:
            self.assertEqual(len(dispatch({'operation':'discover','profile':1})['tables']),1)
            discover.assert_called_once_with(sys.executable,'fixture',True)
            for bad in [{'operation':'discover','profile':True},{'operation':'discover','profile':2},{'operation':'discover','profile':1,'path':'secret'},{'operation':'columns','profile':1,'table':'bad;sql'},{'operation':'delete','profile':1}]:
                with self.assertRaises(InvalidSource):dispatch(bad)
            self.assertEqual(discover.call_count,1)
        with self.assertRaises(InvalidSource):SourceRegistry([self.path]*9)
        with self.assertRaises(InvalidSource):self.registry.dispatch(b'{"operation":"list","operation":"list"}',sys.executable)
    def test_http_session_and_rejected_paths(self):
        dist=Path(self.temp.name)
        (dist/'index.html').write_text('fixture',encoding='utf-8')
        with make_server(0,sys.executable,dist,TOKEN,[self.path]) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                self.assertEqual(request(server,{'operation':'list'},None)[0],401)
                self.assertEqual(request(server,{'operation':'list'},'wrong')[0],401)
                self.assertEqual(request(server,{'operation':'list'})[1]['profiles'],[{'id':1,'engine':'postgres'}])
                with patch('source_profile.pg.discover') as call:
                    self.assertEqual(request(server,{'operation':'discover','profile':1,'path':'private'})[0],422)
                    call.assert_not_called()
            finally:
                server.shutdown()
                thread.join(2)

if __name__=='__main__':unittest.main(verbosity=2)
