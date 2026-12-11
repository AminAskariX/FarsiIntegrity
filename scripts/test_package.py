import hashlib
from pathlib import Path
import tempfile
import unittest
import zipfile
from package import DOCS, package
from verify_package import verify


class PackageTests(unittest.TestCase):
    def make_tree(self, root, windows):
        name = "farsiintegrity.exe" if windows else "farsiintegrity"
        for filename in ["target/release/" + name, *DOCS]:
            path = root / filename
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"synthetic test file")

    def test_artifacts_permissions_and_integrity(self):
        for windows in (False, True):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.make_tree(root, windows)
                archive, digest = package(root, "test-x64", root / "dist", windows)
                self.assertEqual(digest.read_text().split()[0], hashlib.sha256(archive.read_bytes()).hexdigest())
                self.assertEqual(verify(root,archive,windows,False),digest.read_text().split()[0])
                with zipfile.ZipFile(archive) as z:
                    name = "farsiintegrity.exe" if windows else "farsiintegrity"
                    self.assertEqual(set(z.namelist()), {name, *DOCS})
                    self.assertIsNone(z.testzip())
                    self.assertEqual(z.getinfo(name).external_attr >> 16 & 0o777, 0o755)
                with self.assertRaises(FileExistsError):
                    package(root, "test-x64", root / "dist", windows)

    def test_desktop_assets_allowlist_and_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.make_tree(root,False)
            launcher=root/"scripts"/"desktop.py"
            launcher.write_text("fixture")
            assets=root/"studio"/"dist"/"assets"
            assets.mkdir(parents=True)
            (assets.parent/"index.html").write_text("fixture")
            (assets/"index-test.js").write_text("fixture")
            (assets/"private.txt").write_text("private")
            with self.assertRaises(ValueError):
                package(root,"test",root/"dist",False,True)
            (assets/"private.txt").unlink()
            archive,digest=package(root,"test",root/"dist",False,True)
            self.assertEqual(archive.name,"farsiintegrity-desktop-test.zip")
            with zipfile.ZipFile(archive) as z:
                self.assertIsNone(z.testzip())
                self.assertIn("scripts/desktop.py",z.namelist())
                self.assertIn("studio/dist/assets/index-test.js",z.namelist())
                self.assertNotIn("studio/dist/assets/private.txt",z.namelist())
            self.assertEqual(digest.read_text().split()[0],hashlib.sha256(archive.read_bytes()).hexdigest())
            self.assertEqual(verify(root,archive,False,True),digest.read_text().split()[0])

    def test_verifier_rejects_rehashed_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.make_tree(root,False)
            archive,sidecar=package(root,"test",root/"dist",False)
            with zipfile.ZipFile(archive) as z:
                entries=[(i,z.read(i)) for i in z.infolist()]
            archive.unlink()
            with zipfile.ZipFile(archive,"w") as z:
                for i,data in entries:
                    z.writestr(i,b"x"*len(data) if i.filename=="README.md" else data)
            sidecar.write_text(hashlib.sha256(archive.read_bytes()).hexdigest()+"  "+archive.name+"\n",encoding="ascii")
            with self.assertRaises(ValueError):
                verify(root,archive,False,False)

    def test_missing_input_and_bad_label(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(ValueError):
                package(root, "test", root / "dist", False)
            self.assertFalse((root / "dist").exists())
            with self.assertRaises(ValueError):
                package(root, "../escape", root / "dist", False)


if __name__ == "__main__":
    unittest.main()
