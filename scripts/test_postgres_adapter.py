import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
import tempfile
from db_audit import client
from postgres_adapter import columns, audit, discover, identifier, InvalidSource, query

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
    def test_client_preserves_symlink_basename(self):
        with tempfile.TemporaryDirectory() as tmp:
            original=Path(tmp)/"wrapper"
            original.write_text("fixture",encoding="utf-8")
            alias=Path(tmp)/"psql"
            alias.symlink_to(original)
            self.assertEqual(client(alias),str(alias))
            self.assertTrue(Path(client(alias)).is_file())

    def test_normalization_preview_real_database(self):
        from postgres_adapter import preview
        result=preview(PSQL,"fixture","customers","name","preserve")
        self.assertEqual(result,{"schema_version":1,"kind":"sql_normalization_preview",
            "read_only":True,"digits":"preserve","scanned":3,"text_rows":2,
            "changed":1,"collision_groups":0})
        self.assertNotIn("private",json.dumps(result))
        for table,column in [("customer_view","name"),("customers","id"),("large","name"),("oversize","name")]:
            with self.assertRaises(InvalidSource):
                preview(PSQL,"fixture",table,column,"ascii")

    def test_normalization_preview_collision_and_digit_policies(self):
        from db_audit import normalization_preview
        rows=[{"kind":"text","value":s} for s in ("ك١","ک۱","ک1","ک1","می‌رود")]
        rows.append({"kind":"null"})
        for policy,changed in [("ascii",2),("persian",3),("preserve",1)]:
            result=normalization_preview(rows,policy)
            self.assertEqual(result["changed"],changed)
            self.assertEqual(result["collision_groups"],0 if policy=="preserve" else 1)
            self.assertEqual(result["scanned"],6)
            self.assertEqual(result["text_rows"],5)
        for rows_bad in [[{"kind":"oversize"}],[{"kind":"text","value":"x"*4097}],[{"kind":"null"}]*1001]:
            with self.assertRaises(InvalidSource):
                normalization_preview(rows_bad,"ascii")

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
            from test_studio_sources import fixture_http
            fixture_http(self,profile,BINARY)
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
