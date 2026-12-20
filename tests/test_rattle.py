"""The comparison diagnostics need no Rattle installation."""
import hashlib
import os
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from tools import rattle
from tools.rattle import compare


class TestRattleEvidence(unittest.TestCase):
    def test_bad_transitions(self):
        # $80 XOR $80 sets both flags. The old W2 was low. PC wraps on page $3A.
        row = bytes.fromhex("20 80 3a ff 80 00 00 00")
        expected = bytes.fromhex("3a 01 00 01 01 00 00 01")
        compare(row, expected, expected)
        for field in (0, 1, 3, 4, 7):
            with self.subTest(field=field):
                actual = bytearray(expected)
                actual[field] ^= 1
                with self.assertRaisesRegex(ValueError, "record 1 20 80 3a ff"):
                    compare(row * 2, expected * 2, expected + actual)
        with self.assertRaisesRegex(ValueError, "byte counts"):
            compare(row, expected, expected[:-1])


class TestRattleRestore(unittest.TestCase):
    def test_partial_restore_and_bad_archive(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(rattle, "check_fork"):
            root = Path(folder)
            package = root / "tools.tar.gz"
            compiler, checker = (root / name for name in rattle.TOOLS)
            compiler.parent.mkdir(parents=True)
            compiler.write_bytes(b"saved")
            compiler.chmod(0o755)
            with tarfile.open(package, "w:gz") as archive:
                for name in rattle.TOOLS:
                    archive.add(compiler, arcname=name)
            compiler.write_bytes(b"existing")
            digest = hashlib.sha256(package.read_bytes()).hexdigest()
            with patch.object(rattle, "FORK", root), patch.object(rattle, "PACKAGE_SHA256", digest), \
                    patch.dict(os.environ, RATTLE_PACKAGE=str(package)):
                rattle.restore()
                self.assertEqual(compiler.read_bytes(), b"existing")
                self.assertEqual(checker.read_bytes(), b"saved")
                self.assertTrue(os.access(checker, os.X_OK))
                checker.unlink()
                package.write_bytes(b"damaged")
                with self.assertRaisesRegex(SystemExit, "checksum mismatch"):
                    rattle.restore()
                self.assertFalse(checker.exists())
