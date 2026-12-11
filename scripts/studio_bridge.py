"""Loopback-only, bounded read-only bridge to a trusted local Rust binary."""
import argparse
import json
import io
import os
import re
import secrets
from time import monotonic as header_clock
import threading
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from bounded_process import run_bounded, ProcessLimitError
from studio_sources import SourceRegistry, MAX_REQUEST as MAX_SOURCE_REQUEST
from db_audit import InvalidSource

MAX_HEADER_TIME = 10
MAX_CONNECTIONS = 4
MAX_INPUT = 64 * 1024
MAX_OUTPUT = 8 * 1024 * 1024
MAX_RESPONSE = 8 * 1024 * 1024
POLICIES = frozenset(("text", "id", "integer", "decimal", "mobile", "rial", "toman", "jalali"))

class DeadlineReader(io.RawIOBase):
    """Bound aggregate header receive time, including trickle clients."""
    def __init__(self, sock):
        self.sock = sock
        self.deadline = header_clock() + MAX_HEADER_TIME

    def readable(self):
        return True

    def readinto(self, buffer):
        if self.deadline is not None:
            remaining = self.deadline - header_clock()
            if remaining <= 0:
                raise TimeoutError("header deadline")
            self.sock.settimeout(remaining)
        return self.sock.recv_into(buffer)

def typed_command(spec):
    if not spec or len(spec) > 1024:
        return None
    parts = spec.split(",")
    if len(parts) > 100 or any(p.removesuffix("?") not in POLICIES for p in parts):
        return None
    return ("audit-csv", "--schema", spec)
COMMANDS = {
    "/api/audit/text": ("audit", "--jsonl"),
    "/api/audit/csv": ("audit-csv",),
    "/api/audit/jsonl": ("audit-jsonl",),
}
CSP = "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"

def make_server(port, binary, dist, session_token, profile_paths=()):
    sources=SourceRegistry(profile_paths)
    if not isinstance(session_token,str) or not re.fullmatch(r'[A-Za-z0-9_-]{32,128}',session_token,re.ASCII):
        raise ValueError('invalid session token')
    expected_token=session_token.encode('ascii')
    binary = Path(binary).resolve(strict=True)
    dist = Path(dist).resolve(strict=True)
    if not binary.is_file() or not (dist / "index.html").is_file():
        raise ValueError("Build the trusted CLI and Studio first")
    # Only serve the built app's index and flat Vite assets, never source files.
    assets = {"/": dist / "index.html", "/index.html": dist / "index.html"}
    for asset in (dist / "assets").glob("*"):
        if asset.is_file() and not asset.is_symlink() and asset.suffix in {".js", ".css", ".svg", ".png", ".woff2"}:
            assets["/assets/" + asset.name] = asset
    if (dist / "index.html").is_symlink() or (dist / "assets").is_symlink():
        raise ValueError("Unexpected symlink in Studio build")

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(10)
            self.rfile.close()
            self.header_reader = DeadlineReader(self.connection)
            self.rfile = io.BufferedReader(self.header_reader)
            self.close_connection = True

        def parse_request(self):
            accepted = super().parse_request()
            self.header_reader.deadline = None
            self.connection.settimeout(10)
            return accepted

        def log_message(self, *_):
            pass  # No URL, filename, report or source logging.

        def reply(self, status, data, mime="application/json"):
            self.close_connection = True
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-FarsiIntegrity-Bridge", "1")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", CSP)
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(data)

        def reject(self, status):
            self.reply(status, b'{"error":"local request rejected"}')

        def host_ok(self):
            return self.headers.get_all("Host") == [f"127.0.0.1:{self.server.server_port}"]

        def session_ok(self):
            supplied=self.headers.get_all('X-FarsiIntegrity-Session') or []
            return len(supplied)==1 and secrets.compare_digest(supplied[0].encode('utf-8'),expected_token)

        def do_GET(self):
            if not self.host_ok():
                return self.reject(403)
            if self.path == "/api/health":
                return self.reply(200, b'{"bridge_version":1,"read_only":true}')
            if self.path == "/api/session":
                if self.headers.get_all("Origin") is not None:
                    return self.reject(403)
                if not self.session_ok():
                    return self.reject(401)
                return self.reply(200,b'{"bridge_version":2,"read_only":true,"authenticated":true}')
            path = assets.get(self.path)
            if path is None:
                return self.reject(404)
            try:
                data = path.read_bytes()
            except OSError:
                return self.reject(404)
            mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            self.reply(200, data, mime)

        def do_POST(self):
            origin = f"http://127.0.0.1:{self.server.server_port}"
            if (not self.host_ok() or self.headers.get_all("Origin") != [origin]
                    or self.headers.get_all("X-FarsiIntegrity-Local") != ["1"]):
                return self.reject(403)
            if not self.session_ok():
                return self.reject(401)
            schemas = self.headers.get_all("X-FarsiIntegrity-Schema") or []
            source_request=self.path=="/api/sources"
            if source_request:
                if schemas:
                    return self.reject(400)
                command=None
            elif self.path == "/api/audit/typed-csv":
                command = typed_command(schemas[0]) if len(schemas) == 1 else None
                if command is None:
                    return self.reject(400)
            elif self.path in COMMANDS:
                if schemas:
                    return self.reject(400)
                command = COMMANDS[self.path]
            else:
                return self.reject(404)
            content_type="application/json" if source_request else "application/octet-stream"
            if any(self.headers.get_all(h) is not None for h in ("Transfer-Encoding","Content-Encoding","Expect")) or self.headers.get_all("Content-Type") != [content_type]:
                return self.reject(415)
            lengths = self.headers.get_all("Content-Length") or []
            if len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit() or len(lengths[0]) > 7:
                return self.reject(400)
            length = int(lengths[0])
            if length > (MAX_SOURCE_REQUEST if source_request else MAX_INPUT):
                return self.reject(413)
            try:
                # A total body deadline prevents slow trickle uploads from holding the server.
                import time
                deadline = time.monotonic() + 10
                chunks = bytearray()
                while len(chunks) < length:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        return self.reject(408)
                    self.connection.settimeout(remaining)
                    chunk = self.rfile.read1(min(8192, length - len(chunks)))
                    if not chunk:
                        break
                    chunks.extend(chunk)
                self.connection.settimeout(10)
                body = bytes(chunks)
                if len(body) != length:
                    return self.reject(400)
                if source_request:
                    try:
                        response=json.dumps(sources.dispatch(body,binary),ensure_ascii=True,separators=(",",":")).encode("ascii")
                    except (InvalidSource,OSError,ValueError,TypeError,KeyError,RecursionError,ProcessLimitError):
                        return self.reject(422)
                    if len(response)>MAX_RESPONSE:
                        return self.reject(422)
                    return self.reply(200,response)
                result = run_bounded([str(binary), *command], input=body,
                    max_output=MAX_OUTPUT, timeout=15, cwd=dist)
                if result.returncode not in (0, 1):
                    return self.reject(422)
                report = result.stdout.decode("utf-8", errors="strict")
            except TimeoutError:
                return self.reject(408)
            except (OSError, UnicodeError, ProcessLimitError):
                return self.reject(422)
            response = json.dumps({"exit": result.returncode, "report": report},
                                  ensure_ascii=False).encode("utf-8")
            if len(response) > MAX_RESPONSE:
                return self.reject(422)
            self.reply(200, response)

    class QuietServer(ThreadingHTTPServer):
        daemon_threads = True
        slots = threading.BoundedSemaphore(MAX_CONNECTIONS)

        def process_request(self, request, client_address):
            if not self.slots.acquire(blocking=False):
                self.shutdown_request(request)
                return
            try:
                super().process_request(request, client_address)
            except BaseException:
                self.slots.release()
                raise

        def process_request_thread(self, request, client_address):
            try:
                super().process_request_thread(request, client_address)
            finally:
                self.slots.release()

        def handle_error(self, request, client_address):
            pass  # Never emit request exception details or source data.

    return QuietServer(("127.0.0.1", port), Handler)

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=4174)
    parser.add_argument("--binary", type=Path, required=True, help="Trusted local farsiintegrity executable")
    parser.add_argument("--dist", type=Path, default=root / "studio" / "dist")
    parser.add_argument("--profile", type=Path, action="append", default=[], help="Trusted local SQL profile (up to eight)")
    args = parser.parse_args()
    # Environment override supports trusted automation; never pass a token in argv.
    token=os.environ.pop("FI_STUDIO_TOKEN",None) or secrets.token_urlsafe(32)
    with make_server(args.port, args.binary, args.dist,token,args.profile) as server:
        print("Studio session token (keep private): "+token,flush=True)
        print(f"Studio: http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()
