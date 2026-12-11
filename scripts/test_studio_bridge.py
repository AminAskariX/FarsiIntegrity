import http.client
import json
import os
import socket
import time
from pathlib import Path
import threading
import unittest
from unittest.mock import patch
from bounded_process import ProcessLimitError
from studio_bridge import make_server, MAX_INPUT

ROOT = Path(__file__).resolve().parents[1]
TOKEN="fixture_"+"a"*32

class BridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server(0, os.environ["FARSIINTEGRITY_BINARY"], ROOT / "studio" / "dist", TOKEN)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def request(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=20)
        try:
            conn.request(method, path, body, headers or {})
            response = conn.getresponse()
            return response.status, response.read()
        finally:
            conn.close()

    def headers(self):
        return {"Origin": f"http://127.0.0.1:{self.server.server_port}",
                "X-FarsiIntegrity-Local": "1", "X-FarsiIntegrity-Session": TOKEN, "Content-Type": "application/octet-stream"}

    def test_session_auth_required_before_engine_invocation(self):
        headers=self.headers()
        headers.pop("X-FarsiIntegrity-Session")
        with patch("studio_bridge.run_bounded") as run:
            self.assertEqual(self.request("POST","/api/audit/text",b"private",headers)[0],401)
            headers["X-FarsiIntegrity-Session"]="wrong"
            self.assertEqual(self.request("POST","/api/audit/text",b"private",headers)[0],401)
            run.assert_not_called()
        self.assertEqual(self.request("GET","/api/session")[0],401)
        self.assertEqual(self.request("GET","/api/session",headers={"X-FarsiIntegrity-Session":TOKEN,"Origin":"https://remote.test"})[0],403)
        status,body=self.request("GET","/api/session",headers={"X-FarsiIntegrity-Session":TOKEN})
        self.assertEqual((status,json.loads(body)),(200,{"bridge_version":2,"read_only":True,"authenticated":True}))
        self.assertNotIn(TOKEN.encode(),body)

    def test_real_rust_audit_and_privacy(self):
        for mode, source in [("text", "علي-private"), ("csv", "علي-private,ok\n"), ("jsonl", '{"x":"علي-private"}\n')]:
            status, body = self.request("POST", "/api/audit/" + mode, source.encode(), self.headers())
            self.assertEqual(status, 200)
            result = json.loads(body)
            self.assertEqual(result["exit"], 1)
            self.assertIn("unicode.arabic-letter", result["report"])
            self.assertNotIn("private", result["report"])
        status, body = self.request("POST", "/api/audit/text", b"clean", self.headers())
        self.assertEqual((status, json.loads(body)), (200, {"exit": 0, "report": ""}))

    def test_typed_schema_is_allowlisted_and_read_only(self):
        headers = dict(self.headers(), **{"X-FarsiIntegrity-Schema": "id,toman,jalali?"})
        status, body = self.request("POST", "/api/audit/typed-csv", "۰۰۱,1.25,1403-12-30\n".encode(), headers)
        self.assertEqual(status, 200)
        report = json.loads(body)
        self.assertEqual(report["exit"], 1)
        self.assertIn("schema.money", report["report"])
        self.assertNotIn("1.25", report["report"])
        for spec in ["id;touch x", "id,,text", "id??", "--help", ",".join(["id"]*101)]:
            bad = dict(self.headers(), **{"X-FarsiIntegrity-Schema": spec})
            self.assertEqual(self.request("POST", "/api/audit/typed-csv", b"x", bad)[0], 400)
        self.assertEqual(self.request("POST", "/api/audit/typed-csv", b"x", self.headers())[0], 400)
        self.assertEqual(self.request("POST", "/api/audit/text", b"x", headers)[0], 400)
        status, body = self.request("GET", "/api/health")
        self.assertEqual((status, json.loads(body)), (200, {"bridge_version":1,"read_only":True}))

    def test_bridge_output_limit_and_recovery(self):
        with patch("studio_bridge.MAX_OUTPUT", 1):
            self.assertEqual(self.request("POST", "/api/audit/text", "علي".encode(), self.headers()),
                             (422, b'{"error":"local request rejected"}'))
        with patch("studio_bridge.run_bounded", side_effect=ProcessLimitError("private diagnostic")):
            self.assertEqual(self.request("POST", "/api/audit/text", b"x", self.headers()),
                             (422, b'{"error":"local request rejected"}'))
        self.assertEqual(self.request("POST", "/api/audit/text", b"clean", self.headers())[0], 200)

    def test_serialized_response_limit_and_recovery(self):
        with patch("studio_bridge.MAX_RESPONSE", 24):
            self.assertEqual(self.request("POST", "/api/audit/text", "علي".encode(), self.headers()),
                             (422, b'{"error":"local request rejected"}'))
        self.assertEqual(self.request("POST", "/api/audit/text", b"clean", self.headers())[0], 200)

    def test_total_body_deadline_and_recovery(self):
        with patch("time.monotonic", side_effect=[0, 11]):
            self.assertEqual(self.request("POST", "/api/audit/text", b"x", self.headers())[0], 408)
        self.assertEqual(self.request("POST", "/api/audit/text", b"clean", self.headers())[0], 200)

    def test_slow_connection_does_not_block_health(self):
        with socket.create_connection(("127.0.0.1", self.server.server_port), timeout=2) as slow:
            slow.sendall(b"GET / HTTP/1.1\r\n")
            conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=2)
            try:
                conn.request("GET", "/api/health")
                response = conn.getresponse()
                self.assertEqual(response.status, 200)
                response.read()
            finally:
                conn.close()

    def test_total_header_deadline_and_recovery(self):
        with patch("studio_bridge.MAX_HEADER_TIME", 0.3):
            with socket.create_connection(("127.0.0.1", self.server.server_port), timeout=2) as slow:
                slow.sendall(b"GET / HTTP/1.1\r\n")
                time.sleep(0.15)
                slow.sendall(b"X-Slow: ")
                time.sleep(0.25)
                try:
                    self.assertEqual(slow.recv(1), b"")
                except (ConnectionResetError,ConnectionAbortedError):
                    pass
        self.assertEqual(self.request("GET", "/api/health")[0], 200)

    def test_empty_transfer_encoding_rejected(self):
        headers = dict(self.headers(), **{"Transfer-Encoding": ""})
        self.assertEqual(self.request("POST", "/api/audit/text", b"x", headers)[0], 415)

    def test_reject_cross_origin_and_unknown_operation(self):
        for headers in [{}, dict(self.headers(), Origin="https://example.com"), dict(self.headers(), Host="evil.test")]:
            self.assertEqual(self.request("POST", "/api/audit/text", b"x", headers)[0], 403)
        self.assertEqual(self.request("POST", "/api/migrate", b"x", self.headers())[0], 404)
        self.assertEqual(self.request("POST", "/api/audit/text", b"x"*(MAX_INPUT+1), self.headers())[0], 413)
        self.assertEqual(self.request("POST", "/api/audit/jsonl", b"not-json-private", self.headers()), (422,b'{"error":"local request rejected"}'))
        self.assertEqual(self.request("GET", "/../Cargo.toml")[0],404)
        self.assertEqual(self.request("GET", "/")[0],200)

if __name__ == "__main__":
    unittest.main()
