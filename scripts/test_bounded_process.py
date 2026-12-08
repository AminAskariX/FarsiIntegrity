import sys
import time
import unittest
from bounded_process import run_bounded, ProcessLimitError

class ProcessTests(unittest.TestCase):
    def run_python(self, code, data=b'', limit=1024, timeout=5):
        return run_bounded([sys.executable,'-c',code],input=data,max_output=limit,timeout=timeout)
    def test_roundtrip(self):
        data='علي\u2028'.encode()*10000
        result=self.run_python('import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())',data,len(data))
        self.assertEqual(result.stdout,data)
        self.assertEqual(result.returncode,0)
    def test_zero(self):
        self.assertEqual(self.run_python('pass',limit=0).stdout,b'')
        with self.assertRaises(ProcessLimitError):
            self.run_python('print(1)',limit=0)
    def test_overflow(self):
        with self.assertRaises(ProcessLimitError):
            self.run_python('import sys; sys.stdout.buffer.write(b"x"*10000000)',limit=4096)
    def test_deadline(self):
        start=time.monotonic()
        with self.assertRaises(ProcessLimitError):
            self.run_python('import time; time.sleep(60)',b'x'*1000000,timeout=.3)
        self.assertLess(time.monotonic()-start,5)
    def test_redaction(self):
        result=self.run_python('import sys; sys.stderr.write("PRIVATE"); sys.exit(2)')
        self.assertEqual(result.returncode,2)
        self.assertEqual(result.stdout,b'')
        self.assertNotIn('PRIVATE',repr(result))
    def test_launch(self):
        with self.assertRaisesRegex(ProcessLimitError,'^process could not start$'):
            run_bounded(['nonexistent-fi-test-executable'],input=b'',max_output=1,timeout=1)
if __name__=='__main__':
    unittest.main()
