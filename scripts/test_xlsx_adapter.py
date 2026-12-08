import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile
from xlsx_adapter import discover, audit, InvalidWorkbook, MAX_TOTAL

ROOT=Path(__file__).resolve().parents[1]
BINARY=ROOT/"target"/"debug"/("farsiintegrity.exe" if os.name=="nt" else "farsiintegrity")
NS="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL="http://schemas.openxmlformats.org/officeDocument/2006/relationships"

def fixture(path, sheet=None, extra=None):
    parts={
        "xl/workbook.xml":f'<workbook xmlns="{NS}" xmlns:r="{REL}"><sheets><sheet name="Private" sheetId="1" r:id="rId1"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels":f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{REL}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
        "xl/sharedStrings.xml":f'<sst xmlns="{NS}"><si><r><t>ع</t></r><r><t>لي-private</t></r></si></sst>',
        "xl/worksheets/sheet1.xml":sheet or f'<worksheet xmlns="{NS}"><sheetData><row r="7"><c r="B7" t="s"><v>0</v></c><c r="D7" t="inlineStr"><is><t>ك</t></is></c><c r="E7" t="str"><f>SECRET</f><v>ك</v></c><c r="F7"><v>123</v></c></row></sheetData></worksheet>'
    }
    parts.update(extra or {})
    with zipfile.ZipFile(path,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for name,value in parts.items():
            z.writestr(name,value)

class XlsxTests(unittest.TestCase):
    def test_discover_and_real_rust_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"source.xlsx"
            fixture(path)
            before=hashlib.sha256(path.read_bytes()).digest()
            self.assertEqual(discover(path),[{"schema_version":1,"sheet":1}])
            self.assertEqual(discover(path,True)[0]["name"],"Private")
            result=audit(path,1,BINARY)
            self.assertEqual([(r["record"],r["column"],r["byte_offset"]) for r in result],[(7,2,4),(7,4,0)])
            self.assertTrue(all(r["code"]=="unicode.arabic-letter" for r in result))
            self.assertNotIn("private",json.dumps(result))
            self.assertEqual(hashlib.sha256(path.read_bytes()).digest(),before)
    def test_reject_dtd_duplicate_coordinate_and_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bad.xlsx"
            for xml in ['<!DOCTYPE x [<!ENTITY x "private">]><x/>',
                        f'<worksheet xmlns="{NS}"><sheetData><row r="1"><c r="A1"/><c r="A1"/></row></sheetData></worksheet>',
                        f'<worksheet xmlns="{NS}"><sheetData><row r="1"><c r="A2"/></row></sheetData></worksheet>']:
                fixture(path,sheet=xml)
                out=subprocess.run([sys.executable,str(ROOT/"scripts"/"xlsx_adapter.py"),"audit",str(path),"--sheet","1","--binary",str(BINARY)],capture_output=True)
                self.assertEqual(out.returncode,2)
                self.assertEqual(out.stdout,b"")
                self.assertNotIn(b"private",out.stderr)
            fixture(path,extra={"../private":"x"})
            with self.assertRaises(InvalidWorkbook):discover(path)
    def test_uncompressed_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"large.xlsx"
            fixture(path,extra={"unused":b"x"*(MAX_TOTAL+1)})
            with self.assertRaises(InvalidWorkbook):discover(path)

if __name__=="__main__":
    unittest.main()
