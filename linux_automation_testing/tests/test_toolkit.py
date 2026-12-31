import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
import automation_toolkit as toolkit


class ToolkitTests(unittest.TestCase):
    def test_health_report(self):
        self.assertIn("LINUX SYSTEM HEALTH", toolkit.health_report())

    def test_log_scanner(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "sample.log"
            p.write_text("INFO ready\nERROR failed\n", encoding="utf-8")
            matches, scanned = toolkit.scan_logs(p)
            self.assertEqual(scanned, 1)
            self.assertEqual(len(matches), 1)
            self.assertIn("ERROR", matches[0])

    def test_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            source = base / "source"
            source.mkdir()
            (source / "hello.txt").write_text("hello", encoding="utf-8")
            archive = toolkit.create_backup(source, base / "backups")
            self.assertTrue(archive.is_file())
            self.assertGreater(archive.stat().st_size, 0)

    def test_permission_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "one.txt").write_text("one", encoding="utf-8")
            findings, checked = toolkit.permission_audit(folder)
            self.assertEqual(checked, 1)
            self.assertIsInstance(findings, list)


if __name__ == "__main__":
    unittest.main()
