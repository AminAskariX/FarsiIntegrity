"""Real Rust engine approval, immutable source and exclusive output regressions."""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
BINARY=ROOT/"target"/"debug"/("farsiintegrity.exe" if os.name=="nt" else "farsiintegrity")
SCRIPT=ROOT/"scripts"/"sqlite_migration.py"

class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix="fi migration test ")
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.source=self.root/"source.db"
        self.plan=self.root/"approval.json"
        self.output=self.root/"new.db"
        with closing(sqlite3.connect(self.source)) as db, db:
            db.executescript("CREATE TABLE t(id INTEGER PRIMARY KEY,v TEXT CHECK(length(v)>0)); INSERT INTO t VALUES(1,'علي-private'),(2,'safe'),(3,NULL); CREATE TABLE extra(v TEXT); INSERT INTO extra VALUES('ك');")
        self.before=self.source.read_bytes()

    def cli(self,*args,binary=BINARY):
        return subprocess.run([sys.executable,str(SCRIPT),"--db",str(self.source),"--binary",str(binary),*map(str,args)],capture_output=True,timeout=80)

    def prepare(self):
        result=self.cli("plan","--table","t","--column","v","--digits","ascii")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertNotIn(b"private",result.stdout)
        self.assertEqual(self.source.read_bytes(),self.before)
        self.plan.write_bytes(result.stdout)
        plan=json.loads(result.stdout)
        self.assertEqual(plan["changed"],1)
        self.assertEqual(plan["source_sha256"],hashlib.sha256(self.before).hexdigest())
        return plan

    def apply(self,approval,output=None,binary=BINARY):
        return self.cli("apply","--plan",self.plan,"--approve",approval,"--output",output or self.output,binary=binary)

    def rejected(self,result):
        self.assertEqual(result.returncode,2,result.stderr)
        self.assertEqual(result.stdout,b"")
        self.assertNotIn(b"private",result.stderr)

    def test_approved_copy_and_no_overwrite(self):
        plan=self.prepare()
        result=self.apply(plan["approval_sha256"])
        self.assertEqual(result.returncode,0,result.stderr)
        receipt=json.loads(result.stdout)
        self.assertEqual(receipt["approval_sha256"],plan["approval_sha256"])
        self.assertFalse(receipt["source_written"])
        self.assertEqual(receipt["output_sha256"],hashlib.sha256(self.output.read_bytes()).hexdigest())
        self.assertEqual(self.source.read_bytes(),self.before)
        with closing(sqlite3.connect(self.output)) as db, db:
            self.assertEqual(db.execute("SELECT v FROM t ORDER BY id").fetchall(),[("علی-private",),("safe",),(None,)])
            self.assertEqual(db.execute("SELECT v FROM extra").fetchone(),("ك",))
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(),("ok",))
        exported=self.output.read_bytes()
        self.rejected(self.apply(plan["approval_sha256"]))
        self.rejected(self.apply(plan["approval_sha256"],self.source))
        self.assertEqual(self.output.read_bytes(),exported)
        self.assertEqual(self.source.read_bytes(),self.before)

    def test_wrong_approval_changed_plan_or_binary(self):
        plan=self.prepare()
        self.rejected(self.apply("0"*64))
        self.rejected(self.apply(plan["approval_sha256"],binary=Path(sys.executable)))
        self.plan.write_text(json.dumps({**plan,"digits":"persian"}),encoding="utf-8")
        self.rejected(self.apply(plan["approval_sha256"]))
        self.plan.write_text('{"schema_version":1,"schema_version":1}',encoding="utf-8")
        self.rejected(self.apply(plan["approval_sha256"]))
        self.assertFalse(self.output.exists())

    def test_stale_snapshot_and_sidecar(self):
        plan=self.prepare()
        sidecar=Path(str(self.source)+"-wal")
        sidecar.write_bytes(b"fixture")
        self.rejected(self.apply(plan["approval_sha256"]))
        sidecar.unlink()
        with closing(sqlite3.connect(self.source)) as db, db:
            db.execute("INSERT INTO extra VALUES('new')")
        self.rejected(self.apply(plan["approval_sha256"]))
        self.assertFalse(self.output.exists())

    def test_plan_refuses_semantic_collision(self):
        with closing(sqlite3.connect(self.source)) as db, db:
            db.execute("INSERT INTO t VALUES(4,'علی-private')")
        result=self.cli("plan","--table","t","--column","v","--digits","ascii")
        self.rejected(result)
        self.assertFalse(self.output.exists())

    def test_plan_rejects_schema_outside_independent_verification_scope(self):
        # The export engine supports generated columns outside the target table;
        # the stricter independent verifier deliberately rejects such snapshots.
        with closing(sqlite3.connect(self.source)) as db, db:
            db.execute("CREATE TABLE derived(v TEXT, derived_v TEXT GENERATED ALWAYS AS (v || '!') STORED)")
            db.execute("INSERT INTO derived(v) VALUES('safe')")
        before=self.source.read_bytes()
        result=self.cli("plan","--table","t","--column","v","--digits","ascii")
        self.rejected(result)
        self.assertEqual(self.source.read_bytes(),before)
        self.assertFalse(self.output.exists())

if __name__=="__main__":
    unittest.main(verbosity=2)
