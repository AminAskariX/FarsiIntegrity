"""Independent contract regressions with the real local Rust binary."""
import json
import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch
from db_audit import audit_rows, InvalidSource, MAX_ROWS, MAX_TEXT
from postgres_adapter import query as pg_query
from mysql_adapter import query as mysql_query
import tempfile

ROOT=Path(__file__).resolve().parents[1]
BINARY=ROOT/"target"/"debug"/("farsiintegrity.exe" if os.name=="nt" else "farsiintegrity")

class ContractTests(unittest.TestCase):
    def test_real_engine_coordinates_across_batches(self):
        rows=[{"kind":"null"},{"kind":"text","value":"safe\u2028\u2029"}]
        rows.extend({"kind":"text","value":"x"*4000} for _ in range(40))
        rows.append({"kind":"text","value":"آك-private"})
        result=audit_rows(rows,BINARY)
        self.assertEqual(result,[{"schema_version":1,"record":43,"column":1,"byte_offset":2,"code":"unicode.arabic-letter"}])
        self.assertNotIn("private",json.dumps(result))
    def test_reject_limits_and_bad_records(self):
        for rows in [[{"kind":"null"}]*(MAX_ROWS+1),
                     [{"kind":"oversize"}],
                     [{"kind":"text","value":"x"*(MAX_TEXT+1)}],
                     [{"kind":"text","value":12}],
                     [{"kind":"text","value":"safe","raw":"private"}]]:
            with self.assertRaises(InvalidSource):
                audit_rows(rows,BINARY)
    def test_database_json_lines_preserve_unicode_line_separators(self):
        # Synthetic client output, not a database integration test.
        record={"kind":"text","value":"الف\u2028ب\u2029ج"}
        output=(json.dumps(record,ensure_ascii=False)+"\n").encode("utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            defaults=Path(tmp)/"client.cnf"
            defaults.write_text("[client]\n",encoding="utf-8")
            with patch("db_audit.run_bounded",return_value=subprocess.CompletedProcess([],0,stdout=output)):
                self.assertEqual(pg_query(BINARY,"SELECT 1;"),[record])
                self.assertEqual(mysql_query(BINARY,defaults,"SELECT 1;"),[record])
    def test_reject_invalid_engine_coordinates(self):
        row={"schema_version":1,"record":2,"string_index":1,"kind":"value","byte_offset":0,"code":"unicode.arabic-letter"}
        for bad in [row,{**row,"record":1,"byte_offset":100},{**row,"record":1,"schema_version":True},{**row,"record":1,"code":[] }]:
            output=(json.dumps(bad)+"\n").encode()
            with patch("db_audit.run_bounded",return_value=subprocess.CompletedProcess([],1,stdout=output)):
                with self.assertRaises(InvalidSource):
                    audit_rows([{"kind":"text","value":"ك"}],BINARY)

if __name__=="__main__":
    unittest.main()
