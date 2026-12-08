import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
import tempfile
from db_audit import client
from unittest.mock import patch
from postgres_adapter import columns, audit, discover, identifier, InvalidSource, query

ROOT=Path(__file__).resolve().parents[1]
PSQL=Path(os.environ["FI_PSQL"])
BINARY=ROOT/"target"/"debug"/"farsiintegrity"

# Only fixture integration tests may show database client stderr.
# Production adapters continue to discard raw client errors.
def fixture_diagnostics(run):
    def invoke(*args, **kwargs):
        if os.environ.get("FI_SYNTHETIC_FIXTURE")=="1" and kwargs.get("stderr")==subprocess.DEVNULL:
            kwargs["stderr"]=subprocess.PIPE
        result=run(*args, **kwargs)
        if os.environ.get("FI_SYNTHETIC_FIXTURE")=="1" and result.returncode != 0 and isinstance(result.stderr,bytes) and result.stderr:
            print("Synthetic fixture diagnostic:",result.stderr.decode("utf-8",errors="replace")[:2000],file=sys.stderr)
        return result
    return invoke

class PostgreSQLTests(unittest.TestCase):
    def test_discovery_and_real_audit(self):
        with patch("subprocess.run", side_effect=fixture_diagnostics(subprocess.run)):
            tables=discover(PSQL,"fixture")
            self.assertEqual(len(tables),3)
            self.assertNotIn("customer",json.dumps(tables))
            self.assertEqual(discover(PSQL,"fixture",True)[0]["name"],"customers")
            result=audit(PSQL,BINARY,"fixture","customers","name")
            self.assertEqual(len(result),1)
            self.assertEqual(result[0]["code"],"unicode.arabic-letter")
            self.assertNotIn("private",json.dumps(result))
            self.assertEqual(query(PSQL,"SELECT json_build_object('n',count(*)) FROM fixture.customers WHERE name='علي-private';"),[{"n":1}])
    def test_client_preserves_symlink_basename(self):
        with tempfile.TemporaryDirectory() as tmp:
            original=Path(tmp)/"wrapper"
            original.write_text("fixture",encoding="utf-8")
            alias=Path(tmp)/"psql"
            alias.symlink_to(original)
            self.assertEqual(client(alias),str(alias))
            self.assertTrue(Path(client(alias)).is_file())

    def test_column_discovery(self):
        result=columns(PSQL,"fixture","customers")
        self.assertEqual(result,[{"schema_version":1,"column":1,"auditable":False},
                                 {"schema_version":1,"column":2,"auditable":True}])
        self.assertEqual(columns(PSQL,"fixture","customers",True)[1]["name"],"name")
        self.assertEqual(columns(PSQL,"fixture","customer_view"),[])
        with self.assertRaises(InvalidSource):
            columns(PSQL,"fixture","bad;table")

    def test_profile_end_to_end(self):
        import tempfile
        from source_profile import load_profile, execute
        with tempfile.TemporaryDirectory() as tmp:
            profile=Path(tmp)/"source.json"
            profile.write_text(json.dumps({"version":1,"engine":"postgres","client":str(PSQL.absolute()),"schema":"fixture"}),encoding="utf-8")
            p=load_profile(profile)
            tables=execute(p,"discover")
            self.assertEqual(len(tables),3)
            columns=execute(p,"columns","customers")
            self.assertEqual(len(columns),2)
            self.assertEqual([r["auditable"] for r in columns],[False,True])
            findings=execute(p,"audit","customers","name",BINARY)
            self.assertEqual(len(findings),1)
            self.assertEqual(findings[0]["code"],"unicode.arabic-letter")
            self.assertNotIn("private",json.dumps([tables,columns,findings]))
            for operation,table,column,binary in [
                ("audit","customer_view","name",BINARY),
                ("audit","oversize","name",BINARY),
                ("delete",None,None,None)]:
                with self.assertRaises(InvalidSource):
                    execute(p,operation,table,column,binary)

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
