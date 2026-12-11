"""Authenticated loopback-only read-only HTTP API."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import os
import re
import secrets
import sys
import threading
from time import monotonic as header_clock
from fi_sdk import Client, AuditError
from fi_service import OPERATIONS, MAX_REQUEST, decode_request, encode_response, execute

MAX_HEADER_TIME=10
MAX_BODY_TIME=10
MAX_CONNECTIONS=4
TOKEN=re.compile(r'[A-Za-z0-9_-]{32,128}',re.ASCII)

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

def make_server(port,client,token):
    if not isinstance(token,str) or not TOKEN.fullmatch(token):
        raise ValueError('provide a strong API token')
    expected=('Bearer '+token).encode('ascii')

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(10)
            self.rfile.close()
            self.header_reader=DeadlineReader(self.connection)
            self.rfile=io.BufferedReader(self.header_reader)
            self.close_connection=True

        def parse_request(self):
            accepted=super().parse_request()
            self.header_reader.deadline=None
            self.connection.settimeout(10)
            return accepted

        def log_message(self,*_):
            pass

        def send_error(self,code,message=None,explain=None):
            self.reply(code,{'error':'request rejected'})

        def reply(self,status,value):
            payload=encode_response(value)
            self.close_connection=True
            self.send_response(status)
            self.send_header('Content-Type','application/json; charset=utf-8')
            self.send_header('Content-Length',str(len(payload)))
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Security-Policy',"default-src 'none'; frame-ancestors 'none'")
            self.send_header('Connection','close')
            self.end_headers()
            self.wfile.write(payload)

        def authorize(self):
            if self.headers.get_all('Host')!=[f'127.0.0.1:{self.server.server_port}'] or self.headers.get_all('Origin') is not None:
                self.reply(403,{'error':'request rejected'})
                return False
            values=self.headers.get_all('Authorization') or []
            if len(values)!=1 or not secrets.compare_digest(values[0].encode('utf-8'),expected):
                self.reply(401,{'error':'unauthorized'})
                return False
            return True

        def do_GET(self):
            if not self.authorize():return
            if self.path!='/v1/health':return self.reply(404,{'error':'not found'})
            self.reply(200,{'schema_version':1,'read_only':True,'operations':list(OPERATIONS)})

        def do_POST(self):
            if not self.authorize():return
            operation=self.path.removeprefix('/v1/')
            if self.path!='/v1/'+operation or operation not in OPERATIONS:
                return self.reply(404,{'error':'not found'})
            if any(self.headers.get_all(h) is not None for h in ('Transfer-Encoding','Content-Encoding','Expect')) or self.headers.get_all('Content-Type')!=['application/json']:
                return self.reply(415,{'error':'unsupported encoding or media type'})
            lengths=self.headers.get_all('Content-Length') or []
            if len(lengths)!=1 or not re.fullmatch(r'[0-9]{1,7}',lengths[0],re.ASCII):
                return self.reply(400,{'error':'invalid request'})
            length=int(lengths[0])
            if length>MAX_REQUEST:return self.reply(413,{'error':'request too large'})
            try:
                data=bytearray()
                deadline=header_clock()+MAX_BODY_TIME
                while len(data)<length:
                    remaining=deadline-header_clock()
                    if remaining<=0:raise TimeoutError
                    self.connection.settimeout(remaining)
                    chunk=self.rfile.read1(min(65536,length-len(data)))
                    if not chunk:raise AuditError('incomplete request')
                    data.extend(chunk)
                self.connection.settimeout(10)
                arguments=decode_request(bytes(data))
            except TimeoutError:
                self.connection.settimeout(2)
                return self.reply(408,{'error':'request timeout'})
            except (AuditError,OSError):
                return self.reply(400,{'error':'invalid request'})
            try:
                result=execute(client,operation,arguments)
                encode_response(result)
            except AuditError:
                return self.reply(422,{'error':'audit rejected; discard result'})
            self.reply(200,result)

    class Server(ThreadingHTTPServer):
        daemon_threads=True
        def __init__(self,*args):
            self.slots=threading.BoundedSemaphore(MAX_CONNECTIONS)
            super().__init__(*args)
        def process_request(self,request,client_address):
            # Allow brief handler teardown without increasing the active-handler ceiling.
            # Saturated connections still close after at most 100 ms of admission wait.
            if not self.slots.acquire(timeout=0.1):
                self.shutdown_request(request)
                return
            try:
                super().process_request(request,client_address)
            except BaseException:
                self.slots.release()
                raise
        def process_request_thread(self,request,client_address):
            try:
                super().process_request_thread(request,client_address)
            finally:
                self.slots.release()
        def handle_error(self,request,client_address):
            pass
    return Server(('127.0.0.1',port),Handler)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary',required=True)
    parser.add_argument('--port',type=int,default=4175)
    args=parser.parse_args()
    # Do not propagate this API credential to child CLI environments.
    token=os.environ.pop('FI_API_TOKEN',None)
    try:
        with make_server(args.port,Client(args.binary),token) as server:
            print(f'Local API: http://127.0.0.1:{server.server_port}',file=sys.stderr,flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        return 0
    except (OSError,ValueError,AuditError):
        print('API startup rejected',file=sys.stderr)
        return 2
    return 0

if __name__=='__main__':sys.exit(main())
