"""Deterministic admission tests for the bounded local API connection pool."""
import http.client
import json
import secrets
import threading
import time
import unittest
from unittest.mock import Mock
from fi_api import make_server, MAX_CONNECTIONS

class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.token=secrets.token_urlsafe(32)
        self.server=make_server(0,Mock(),self.token)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.addCleanup(self.stop)

    def stop(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(2)

    def request(self):
        conn=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=2)
        try:
            conn.request('GET','/v1/health',headers={'Authorization':'Bearer '+self.token})
            response=conn.getresponse()
            return response.status,json.loads(response.read())
        finally:conn.close()

    def test_brief_slot_turnover(self):
        entered=threading.Event()
        slots=self.server.slots
        for _ in range(MAX_CONNECTIONS):self.assertTrue(slots.acquire(blocking=False))
        original=slots.acquire
        def observed(*args,**kwargs):
            entered.set()
            return original(*args,**kwargs)
        slots.acquire=observed
        released=threading.Event()
        def turnover():
            if entered.wait(1):
                time.sleep(.015)
                slots.release()
                released.set()
        thread=threading.Thread(target=turnover,daemon=True)
        thread.start()
        try:
            status,result=self.request()
            self.assertEqual(status,200)
            self.assertTrue(result['read_only'])
        finally:
            thread.join(2)
            slots.acquire=original
            for _ in range(MAX_CONNECTIONS-int(released.is_set())):slots.release()

    def test_full_capacity_still_rejects_and_recovers(self):
        for _ in range(MAX_CONNECTIONS):self.assertTrue(self.server.slots.acquire(blocking=False))
        start=time.monotonic()
        try:
            with self.assertRaises((http.client.RemoteDisconnected,ConnectionResetError,ConnectionAbortedError,BrokenPipeError)):
                self.request()
            self.assertLess(time.monotonic()-start,1.5)
        finally:
            for _ in range(MAX_CONNECTIONS):self.server.slots.release()
        status,result=self.request()
        self.assertEqual(status,200)
        self.assertTrue(result['read_only'])

if __name__=='__main__':unittest.main(verbosity=2)
