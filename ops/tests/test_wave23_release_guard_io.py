import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ops import release_guard as guard


class Wave23IOTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / "data.json"

    def test_normal(self):
        guard._atomic_write(self.path, '{"ok": true}')
        self.assertEqual(guard._json(self.path), {"ok": True})

    def test_symlink_read(self):
        target = self.root / "target"
        target.write_text("{}")
        self.path.symlink_to(target)
        with self.assertRaises((ValueError, OSError)):
            guard._read_text(self.path)

    def test_symlink_write(self):
        target = self.root / "target"
        target.write_text("unchanged")
        self.path.symlink_to(target)
        with self.assertRaises(ValueError):
            guard._atomic_write(self.path, "new")
        self.assertEqual(target.read_text(), "unchanged")

    def test_directory_read(self):
        self.path.mkdir()
        with self.assertRaises((ValueError, OSError)):
            guard._read_text(self.path)

    def test_size_limits(self):
        self.path.write_text("12345")
        with patch.object(guard, "MAX_FILE_BYTES", 4):
            with self.assertRaises(ValueError):
                guard._read_text(self.path)
            with self.assertRaises(ValueError):
                guard._atomic_write(self.path, "12345")

    def test_nonfinite_constants(self):
        for value in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(value=value):
                self.path.write_text('{"value": ' + value + '}')
                with self.assertRaises(ValueError):
                    guard._json(self.path)

    def test_replace_failure_preserves_old_file(self):
        self.path.write_text("old")
        with patch.object(guard.os, "replace", side_effect=OSError("test")):
            with self.assertRaises(OSError):
                guard._atomic_write(self.path, "new")
        self.assertEqual(self.path.read_text(), "old")
        self.assertEqual(list(self.root.glob(".release-*")), [])

    def test_cli_help(self):
        with self.assertRaises(SystemExit) as result:
            guard.main(["--help"])
        self.assertEqual(result.exception.code, 0)
