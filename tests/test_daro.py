"""Opt-in 015-30 handshake at the native terminal."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from tools.console import command, display, encode


class Daro(unittest.TestCase):
    def run_printer(self, profile=None, *, attached=True):
        env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
        lines = ["СЕЛЕКТ(3,12,100)", 'ПЕЧАТЬ("ABC",)']
        with tempfile.TemporaryDirectory() as folder:
            paper = Path(folder) / "paper"
            if attached:
                env["ISKRA_PRINTER"] = str(paper)
            if profile is not None:
                env["ISKRA_DARO"] = profile
            proc = subprocess.run(
                command(),
                input=b"".join(map(encode, lines)),
                env=env,
                capture_output=True,
                check=False,
                timeout=15,
            )
            return proc, paper.read_bytes() if paper.exists() else None

    def test_waits(self):
        for profile in (None, "0,0,0", "2,2,0", "0,17,0"):
            with self.subTest(profile=profile):
                run, paper = self.run_printer(profile)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertEqual(paper, b"ABC\n\r")
                self.assertNotIn("OШИБKA", display(run.stdout))

    def test_failure_after_selection(self):
        fault, paper = self.run_printer("2,2,1")
        self.assertEqual(fault.returncode, 0, fault.stderr)
        self.assertEqual(paper, b"")
        self.assertIn("OШИБKA 44", display(fault.stdout))
        absent, paper = self.run_printer(attached=False)
        self.assertEqual(absent.returncode, 0, absent.stderr)
        self.assertIsNone(paper)
        self.assertIn("OШИБKA 43", display(absent.stdout))

    def test_bad_settings(self):
        for profile in ("", "1,1", "-1,1,1", "4294967296,0,0", "0,0,2", "0,0,1."):
            with self.subTest(profile=profile):
                run, _ = self.run_printer(profile)
                self.assertEqual(run.returncode, 2)
                self.assertIn(b"ISKRA_DARO", run.stderr)
        run, _ = self.run_printer("0,0,0", attached=False)
        self.assertEqual(run.returncode, 2)
