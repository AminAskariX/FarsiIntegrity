import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from postgres_adapter import audit, discover, identifier, InvalidSource, query

ROOT=Path(__file__).resolve().parents[1]
PSQL=Path(os.environ["FI_PSQL"])
BINARY=ROOT/"target"/"debug"/"farsiintegrity"

class PostgreSQLTests(unittest.TestCase):
    def test_discovery_and_real_audit(self):
        tables=discover(PSQL,"fixture")
        self.assertEqual(len(tables),3)
        self.assertNotIn("customer",json.dumps(tables))
        self.assertEqual(discover(PSQL,"fixture",True)[0]["name"],"customers")
        result=audit(PSQL,BINARY,"fixture","customers","name")
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]["code"],"unicode.arabic-letter")
        self.assertNotIn("private",json.dumps(result))
        self.assertEqual(query(PSQL,"SELECT json_build_object('n',count(*)) FROM fixture.customers WHERE name='علي-private';"),[{"n":1}])
    def test_reject_unsupported_sources_and_limits(self):
        for table,column in [("customer_view","name"),("customers","id"),("large","name"),("oversize","name"),("customers; DROP TABLE x","name")]:
            with self.assertRaises(InvalidSource):
                audit(PSQL,BINARY,"fixture",table,column)
        for name in ['a"b',"foo;bar","x\n\\q",""]:
            with self.assertRaises(InvalidSource):identifier(name)
        with self.assertRaises(InvalidSource):
            query(PSQL,"DELETE FROM fixture.customers;")
    def test_cli_redacts_connection_and_data_errors(self):
        out=subprocess.run([sys.executable,str(ROOT/"scripts"/"postgres_adapter.py"),"--psql",str(PSQL),"--schema","fixture","audit","--table","oversize","--column","name","--binary",str(BINARY)],capture_output=True)
        self.assertEqual(out.returncode,2)
        self.assertEqual(out.stdout,b"")
        self.assertNotIn(b"private",out.stderr)

if __name__=="__main__":
    unittest.main()
