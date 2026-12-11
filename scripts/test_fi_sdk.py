import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from bounded_process import Result, ProcessLimitError
from fi_sdk import Client, AuditError, Finding, MAX_INPUT, MAX_OUTPUT

class ContractTests(unittest.TestCase):
    def setUp(self):
        self.client=Client(sys.executable)
    def response(self, row, exit=1):
        return patch('fi_sdk.run_bounded',return_value=Result(exit,(json.dumps(row)+'\n').encode()))
    def test_reject_invalid_input_without_process(self):
        with patch('fi_sdk.run_bounded') as run:
            for value in [b'x'*(MAX_INPUT+1),b'\xff','not bytes']:
                with self.assertRaises(AuditError):self.client.audit_text(value)
            for rules in [[],['text;cmd'],['id??'],['--help'],['id']*1025]:
                with self.assertRaises(AuditError):self.client.audit_csv(b'a',rules)
            for cols in [[],[0],[1,1],[True],[1]*9]:
                with self.assertRaises(AuditError):self.client.candidates_csv(b'a',cols)
            run.assert_not_called()
    def test_strict_report_contract(self):
        base={'schema_version':1,'line':1,'byte_offset':0,'code':'unicode.arabic-letter'}
        for row in [{**base,'raw':'PRIVATE'},{**base,'schema_version':True},{**base,'line':False},{**base,'code':'unknown'},{**base,'byte_offset':-1},{**base,'code':[]}]:
            with self.response(row),self.assertRaises(AuditError) as e:self.client.audit_text(b'abc')
            self.assertNotIn('PRIVATE',str(e.exception))
        with self.response(base,2),self.assertRaises(AuditError):self.client.audit_text(b'abc')
        with self.response(base,0),self.assertRaises(AuditError):self.client.audit_text(b'abc')
        for raw in [b'{"schema_version":1,"schema_version":1}\n',b'\xff',b'x'*(MAX_OUTPUT+1),b'{"schema_version":NaN}']:
            with patch('fi_sdk.run_bounded',return_value=Result(1,raw)),self.assertRaises(AuditError):self.client.audit_text(b'a')
    def test_exact_command_allowlist(self):
        with patch('fi_sdk.run_bounded',return_value=Result(0,b'')) as run:
            r=self.client.audit_csv(b'abc',['id','toman?'])
            self.assertEqual(r.exit_code,0)
            self.assertEqual(run.call_args.args[0][1:],['audit-csv','--schema','id,toman?'])
            self.assertEqual(run.call_args.kwargs['max_output'],MAX_OUTPUT)
        with patch('fi_sdk.run_bounded',side_effect=ProcessLimitError('PRIVATE')),self.assertRaises(AuditError) as e:self.client.audit_text(b'a')
        self.assertNotIn('PRIVATE',str(e.exception))
    def test_composite_contract(self):
        base={'schema_version':1,'columns':[2,1],'group':1,'records':[1,3]}
        with self.response(base) as run:
            self.assertEqual(self.client.candidates_csv(b'a,b',[2,1]).groups,((1,3),))
            self.assertEqual(run.call_args.args[0][1:],['candidates-csv','--columns','2,1'])
        for row in [{**base,'columns':[1,2]},{**base,'records':[2,1]},{**base,'records':[1,1]},{**base,'raw':'PRIVATE'}]:
            with self.response(row),self.assertRaises(AuditError):self.client.candidates_csv(b'a,b',[2,1])
        second={**base,'group':2,'records':[2,3]}
        raw='\n'.join(map(json.dumps,[base,second])).encode()
        with patch('fi_sdk.run_bounded',return_value=Result(1,raw)),self.assertRaises(AuditError):self.client.candidates_csv(b'a,b',[2,1])

class RealEngineTests(unittest.TestCase):
    def setUp(self):
        binary=Path(__file__).resolve().parents[1]/'target'/'debug'/('farsiintegrity.exe' if os.name=='nt' else 'farsiintegrity')
        self.client=Client(binary)
    def test_text_and_clean(self):
        self.assertEqual(self.client.audit_text('علي-private\n'.encode()).findings,(Finding('unicode.arabic-letter',1,4),))
        self.assertEqual(self.client.audit_text('علی'.encode()).exit_code,0)
    def test_csv_policies(self):
        result=self.client.audit_csv('علي,1.25\n'.encode(),['text','toman'])
        self.assertEqual(result.findings,(Finding('unicode.arabic-letter',1,4,column=1),Finding('schema.money',1,0,column=2)))
    def test_jsonl_keys_and_values(self):
        r=self.client.audit_jsonl('{"ك":"علي"}\n'.encode())
        self.assertEqual(r.findings,(Finding('unicode.arabic-letter',1,0,string_index=1,kind='key'),Finding('unicode.arabic-letter',1,4,string_index=2,kind='value')))
        with self.assertRaises(AuditError):self.client.audit_jsonl(b'{"x":"ok","x":"bad"}\n')
    def test_single_column_candidates(self):
        self.assertEqual(self.client.candidates_csv('۰۰۱\n001\n1\n'.encode(),[1]).groups,((1,2),))
        with self.assertRaises(AuditError):self.client.candidates_csv(b'a,b\nc\n',[2])
    def test_real_composite(self):
        self.assertEqual(self.client.candidates_csv('علي,۰۰۱\nعلی,001\nعلی,1\n'.encode(),[1,2]).groups,((1,2),))

if __name__=='__main__':unittest.main(verbosity=2)
