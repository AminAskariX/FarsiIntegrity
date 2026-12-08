import hashlib
from pathlib import Path
import tempfile
import unittest
import zipfile
from package import DOCS, package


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
                with zipfile.ZipFile(archive) as z:
                    name = "farsiintegrity.exe" if windows else "farsiintegrity"
                    self.assertEqual(set(z.namelist()), {name, *DOCS})
                    self.assertIsNone(z.testzip())
                    self.assertEqual(z.getinfo(name).external_attr >> 16 & 0o777, 0o755)
                with self.assertRaises(FileExistsError):
                    package(root, "test-x64", root / "dist", windows)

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
