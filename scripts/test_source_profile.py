import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from source_profile import load_profile,execute,InvalidSource

class Profiles(unittest.TestCase):
    def test_strict_profile_and_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"profile.json"
            p={"version":1,"engine":"postgres","client":sys.executable,"schema":"fixture"}
            path.write_text(json.dumps(p),encoding="utf-8")
            self.assertEqual(load_profile(path),p)
            with patch("source_profile.pg.columns",return_value=[{"column":1}]) as call:
                self.assertEqual(execute(p,"columns","customers"),[{"column":1}])
                call.assert_called_once_with(sys.executable,"fixture","customers",False)
            for bad in [{**p,"password":"secret"},{**p,"version":True},{**p,"schema":"pg_catalog"},{**p,"client":"relative"},{**p,"engine":"sqlite"}]:
                path.write_text(json.dumps(bad),encoding="utf-8")
                with self.assertRaises(InvalidSource):
                    load_profile(path)
            path.write_text('{"version":1,"version":1}',encoding="utf-8")
            with self.assertRaises(InvalidSource):
                load_profile(path)
            path.write_bytes(b" "*8193)
            with self.assertRaises(InvalidSource):
                load_profile(path)
    def test_mysql_dispatch_and_no_write(self):
        p={"engine":"mysql","client":sys.executable,"defaults":"fixture.cnf","schema":"fixture"}
        with patch("source_profile.my.audit",return_value=[]) as call:
            self.assertEqual(execute(p,"audit","customers","name",sys.executable),[])
            call.assert_called_once_with(sys.executable,"fixture.cnf",sys.executable,"fixture","customers","name")
        for op in ("delete","query","migrate"):
            with self.assertRaises(InvalidSource):
                execute(p,op)
        with self.assertRaises(InvalidSource):
            execute(p,"discover","customers")

if __name__=="__main__":
    unittest.main()
