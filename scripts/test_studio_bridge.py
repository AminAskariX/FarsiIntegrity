import http.client
import json
import os
from pathlib import Path
import threading
import unittest
from studio_bridge import make_server, MAX_INPUT

ROOT = Path(__file__).resolve().parents[1]

class BridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server(0, os.environ["FARSIINTEGRITY_BINARY"], ROOT / "studio" / "dist")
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
                "X-FarsiIntegrity-Local": "1", "Content-Type": "application/octet-stream"}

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
