from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from verify_migration import verify,canonical,digest,engine_hash,normalize,VerificationError
from sqlite_migration import build_plan

ROOT=Path(__file__).resolve().parents[1]
BINARY=ROOT/'target'/'debug'/('farsiintegrity.exe' if os.name=='nt' else 'farsiintegrity')

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.source=self.root/'source.db'; self.output=self.root/'output.db'
        self.binary=BINARY
        with closing(sqlite3.connect(self.source)) as c,c:
            c.executescript("CREATE TABLE t(id INTEGER PRIMARY KEY,v TEXT,n BLOB); CREATE TABLE extra(k TEXT PRIMARY KEY,v REAL) WITHOUT ROWID; INSERT INTO extra VALUES('one',1.5); INSERT INTO t VALUES(1,'علي ٠۰1‌ى ك',X'0001'),(2,'safe',NULL),(3,NULL,X'');")
        self.output.write_bytes(self.source.read_bytes())
        self.edit("UPDATE t SET v='علی 001‌ی ک' WHERE id=1")
        self.plan={'schema_version':1,'kind':'sqlite_copy_plan','source_sha256':digest(self.source.read_bytes()),'engine_sha256':engine_hash(self.binary),'table':'t','column':'v','digits':'ascii','scanned':3,'text_rows':2,'changed':1}
        self.plan['approval_sha256']=digest(canonical(self.plan)); self.receipt={'schema_version':1,'kind':'sqlite_copy_receipt','approval_sha256':self.plan['approval_sha256'],'source_sha256':self.plan['source_sha256'],'engine_sha256':self.plan['engine_sha256'],'source_written':False,'copy_committed':True,'changed':1}; self.rehash()
    def edit(self,sql):
        with closing(sqlite3.connect(self.output)) as c,c: c.executescript(sql)
    def rehash(self): self.receipt['output_sha256']=digest(self.output.read_bytes())
    def check(self): return verify(self.source,self.output,self.binary,self.plan,self.receipt,self.plan['approval_sha256'])
    def reject(self):
        with self.assertRaises(VerificationError): self.check()
    def test_success_preserves_files(self):
        before=[p.read_bytes() for p in (self.source,self.output)]; r=self.check()
        self.assertEqual((r['rows_verified'],r['tables_verified'],r['changed']),(4,2,1)); self.assertTrue(r['expected_values_verified']); self.assertEqual(before,[p.read_bytes() for p in (self.source,self.output)])
    def test_wrong_target_even_with_new_receipt_hash(self):
        self.edit("UPDATE t SET v='wrong' WHERE id=1"); self.rehash(); self.reject()
    def test_other_column_even_with_new_receipt_hash(self):
        self.edit("UPDATE t SET n=X'02' WHERE id=1"); self.rehash(); self.reject()
    def test_other_table_even_with_new_receipt_hash(self):
        self.edit("UPDATE extra SET v=2.5"); self.rehash(); self.reject()
    def test_schema_tampering(self):
        self.edit('CREATE INDEX extra_index ON extra(v)'); self.rehash(); self.reject()
    def test_repeated_rejections_close_temporary_databases(self):
        self.edit('CREATE INDEX extra_index ON extra(v)'); self.rehash()
        for _ in range(3): self.reject()
        self.edit('DROP INDEX extra_index'); self.rehash()
        self.assertTrue(self.check()['expected_values_verified'])
    def test_missing_row(self):
        self.edit('DELETE FROM t WHERE id=2'); self.rehash(); self.reject()
    def test_unapproved_plan(self):
        self.plan['digits']='persian'; self.reject()
    def test_wrong_receipt_digest(self):
        self.receipt['output_sha256']='0'*64; self.reject()
    def test_sidecar_rejected(self):
        Path(str(self.output)+'-wal').write_bytes(b'x'); self.reject()
    def test_source_changed(self):
        with closing(sqlite3.connect(self.source)) as c,c: c.execute("UPDATE t SET v='tampered' WHERE id=2")
        self.reject()
    def test_digit_policies(self):
        self.assertEqual(normalize("يىك ٠۰0‌", "preserve"),"ییک ٠۰0‌")
        self.assertEqual(normalize("يىك ٠۰0‌", "persian"),"ییک ۰۰۰‌")
        self.assertEqual(normalize("يىك ٠۰0‌", "ascii"),"ییک 000‌")
    def test_cli_rejects_without_raw_data(self):
        plan=self.root/"plan.json"; receipt=self.root/"receipt.json"
        plan.write_bytes(canonical(self.plan)); receipt.write_bytes(canonical(self.receipt))
        args=[sys.executable,str(Path(__file__).with_name("verify_migration.py")),"--source",str(self.source),"--output",str(self.output),"--binary",str(self.binary),"--plan",str(plan),"--receipt",str(receipt),"--approve",self.plan["approval_sha256"]]
        good=subprocess.run(args,capture_output=True,timeout=30)
        self.assertEqual(good.returncode,0,good.stderr); self.assertTrue(json.loads(good.stdout)["expected_values_verified"])
        self.edit("UPDATE t SET v='PRIVATE' WHERE id=1"); self.rehash(); receipt.write_bytes(canonical(self.receipt))
        bad=subprocess.run(args,capture_output=True,timeout=30)
        self.assertEqual(bad.returncode,2); self.assertEqual(bad.stdout,b""); self.assertNotIn(b"PRIVATE",bad.stderr)
    def test_actual_rust_rehearsal(self):
        p=subprocess.run([str(self.binary),'rehearse-sqlite','--db',str(self.source),'--table','t','--column','v','--digits','ascii'],capture_output=True,timeout=30)
        self.assertEqual(p.returncode,1,p.stderr); report=json.loads(p.stdout)
        self.assertEqual([report[k] for k in ('scanned','text_rows','changed')],[3,2,1]); self.assertFalse(report['constraint_blocked']); self.assertTrue(report['rollback_verified']); self.assertTrue(self.check()['expected_values_verified'])
    def test_actual_plan_apply_verify(self):
        original=self.source.read_bytes()
        destination=self.root/'engine-output.db'
        plan=build_plan(self.source,self.binary,'t','v','ascii')
        receipt=build_plan(self.source,self.binary,'t','v','ascii',plan,destination)
        output=destination.read_bytes()
        result=verify(self.source,destination,self.binary,plan,receipt,plan['approval_sha256'])
        self.assertEqual((result['rows_verified'],result['changed']),(4,1))
        self.assertEqual(self.source.read_bytes(),original)
        self.assertEqual(destination.read_bytes(),output)

if __name__=='__main__':unittest.main(verbosity=2)
