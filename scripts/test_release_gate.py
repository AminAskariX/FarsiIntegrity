import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
from release_gate import select_run,verify_platform

SHA="a"*40

class GateTests(unittest.TestCase):
    def row(self,**changes):
        return {"head_sha":SHA,"head_branch":"main","event":"push","run_number":1,"run_attempt":1,"id":1,"status":"completed","conclusion":"success",**changes}
    def test_exact_commit_and_latest_attempt(self):
        self.assertEqual(select_run([self.row(),self.row(head_sha="b"*40,id=2)],SHA),{"id":1,"attempt":1})
        self.assertEqual(select_run([self.row(),self.row(run_attempt=2)],SHA),{"id":1,"attempt":2})
        self.assertNotEqual(select_run([self.row()],SHA),select_run([self.row(run_attempt=2)],SHA))
        for rows in [[],[self.row(head_sha="b"*40)],[self.row(event="pull_request")],[self.row(),self.row(run_number=2,id=2,status="in_progress",conclusion=None)],[self.row(),self.row(run_attempt=2,conclusion="failure")]]:
            with self.assertRaises(ValueError):select_run(rows,SHA)

    def fixture(self,root,wrong_engine=False):
        for desktop in (False,True):
            path=root/("farsiintegrity"+("-desktop" if desktop else "")+"-Linux-X64.zip")
            items={"farsiintegrity":b"engine2" if desktop and wrong_engine else b"engine","README.md":b"readme","LICENSE":b"license","Cargo.lock":b"lock"}
            if desktop:items.update({"scripts/desktop.py":b"launcher","studio/dist/index.html":b"html","studio/dist/assets/app.js":b"js"})
            with zipfile.ZipFile(path,"w") as z:
                for name,payload in items.items():
                    info=zipfile.ZipInfo(name)
                    info.create_system=3
                    info.external_attr=(0o100755 if name=="farsiintegrity" else 0o100644)<<16
                    z.writestr(info,payload)
            path.with_suffix(".zip.sha256").write_text(hashlib.sha256(path.read_bytes()).hexdigest()+"  "+path.name+"\n",encoding="ascii")
        workloads=[{"name":n,"input_rows":r,"output_rows":o,"correctness_verified":True,"seconds_samples":[1,1,1]} for n,r,o in [("csv_clean_million",1000000,0),("jsonl_sparse_findings",100000,1000),("composite_pairs",100000,50000)]]
        report={"schema_version":1,"synthetic_only":True,"binary_sha256":hashlib.sha256(b"engine").hexdigest(),"repetitions":3,"workloads":workloads}
        (root/"benchmark-Linux-X64.json").write_text(json.dumps(report),encoding="utf-8")

    def test_matching_archive_and_benchmark(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.fixture(root)
            self.assertEqual(verify_platform(root,"Linux-X64")["cli"]["binary_sha256"],hashlib.sha256(b"engine").hexdigest())
            p=root/"benchmark-Linux-X64.json"
            report=json.loads(p.read_text())
            report["binary_sha256"]="0"*64
            p.write_text(json.dumps(report))
            with self.assertRaises(ValueError):verify_platform(root,"Linux-X64")

    def test_different_engine_and_tampered_checksum(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.fixture(root,True)
            with self.assertRaises(ValueError):verify_platform(root,"Linux-X64")
            self.fixture(root)
            (root/"farsiintegrity-Linux-X64.zip.sha256").write_text("0"*64)
            with self.assertRaises(ValueError):verify_platform(root,"Linux-X64")

if __name__=="__main__":unittest.main(verbosity=2)
