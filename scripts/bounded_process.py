"""Bounded capture for trusted local executables, not a process sandbox."""
from dataclasses import dataclass
import os
import subprocess
import threading
import time

class ProcessLimitError(Exception):
    pass

@dataclass(frozen=True)
class Result:
    returncode: int
    stdout: bytes

def run_bounded(args, *, input, max_output, timeout, env=None, cwd=None):
    if not isinstance(input, bytes) or type(max_output) is not int or max_output < 0 or not 0 < timeout <= 300:
        raise ProcessLimitError("invalid process limits")
    output = bytearray()
    stop, reader_done, writer_done, failed = (threading.Event() for _ in range(4))
    deadline = time.monotonic() + timeout
    try:
        proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, env=env, cwd=cwd, shell=False, bufsize=0)
    except (OSError, ValueError, TypeError):
        raise ProcessLimitError("process could not start") from None
    def read():
        try:
            while not stop.is_set():
                chunk = os.read(proc.stdout.fileno(), min(65536, max_output-len(output)+1))
                if not chunk:
                    break
                if len(chunk)>max_output-len(output):
                    failed.set()
                    break
                output.extend(chunk)
        except (OSError, ValueError):
            failed.set()
        finally:
            proc.stdout.close()
            reader_done.set()
    def write():
        try:
            view = memoryview(input)
            while view and not stop.is_set():
                n = os.write(proc.stdin.fileno(), view[:65536])
                if n<=0:
                    failed.set()
                    break
                view = view[n:]
        except (OSError, ValueError):
            failed.set()
        finally:
            proc.stdin.close()
            writer_done.set()
    threads = [threading.Thread(target=read, daemon=True), threading.Thread(target=write, daemon=True)]
    try:
        for thread in threads:
            thread.start()
        while True:
            if failed.is_set():
                raise ProcessLimitError("process output or I/O limit exceeded")
            if time.monotonic()>=deadline:
                raise ProcessLimitError("process deadline exceeded")
            code=proc.poll()
            if code is not None and reader_done.is_set() and writer_done.is_set():
                if failed.is_set():
                    raise ProcessLimitError("process output or I/O limit exceeded")
                return Result(code, bytes(output))
            time.sleep(.005)
    finally:
        stop.set()
        if proc.poll() is None:
            try:
                proc.kill()
                proc.wait(timeout=1)
            except (OSError, subprocess.TimeoutExpired):
                pass
        for thread in threads:
            if thread.ident is not None:
                thread.join(timeout=.1)
