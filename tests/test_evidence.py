import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import evidence


class Provenance(unittest.TestCase):
    def test_change_detection(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(evidence, "inputs") as inputs,
            patch.object(evidence, "git", return_value="pin"),
            patch.object(evidence, "versions", return_value={}),
        ):
            path = Path(tmp, "coverage.json")
            path.write_text('{"cases":[]}')
            with self.assertRaisesRegex(ValueError, "lacks provenance"):
                evidence.validate(path)
            inputs.return_value = {"rtl/alu.sv": "first"}
            evidence.stamp(path, "rtl-verify")
            self.assertEqual(evidence.validate(path), {"cases": []})
            inputs.return_value = {"rtl/alu.sv": "second"}
            with self.assertRaisesRegex(ValueError, "rtl/alu.sv.*make rtl-verify"):
                evidence.validate(path)
            inputs.return_value = {"rtl/alu.sv": "first"}
            path.write_text("{}")
            with self.assertRaisesRegex(ValueError, "coverage.json"):
                evidence.validate(path)

    def test_doctor(self):
        tools = dict.fromkeys(evidence.REQUIRED, "/bin/tool")
        clean = " 1234 third_party/a (heads/main)\n"
        self.assertEqual(evidence.problems((3, 11), tools, clean), [])
        state = "+1234 third_party/a (heads/main)\n-5678 third_party/b\n"
        found = evidence.problems((3, 9), {**tools, "node": None}, state)
        self.assertEqual(len(found), 4)
        for text, part in zip(found, ["3.9", "node", "a differs", "b is not"]):
            self.assertIn(part, text)

    def test_solver_version(self):
        self.assertIn("make sources", evidence.solver(None))
        with patch.object(evidence.subprocess, "check_output") as run:
            run.return_value = f"Z3 version {evidence.Z3} - 64 bit\n"
            self.assertEqual(evidence.solver("/bin/z3"), "/bin/z3")
            run.return_value = "Z3 version 5.5.0 - 64 bit\n"
            self.assertIn("make sources", evidence.solver("/bin/z3"))

    def test_export_rejects_uncommitted_pin(self):
        with (
            patch.object(evidence, "git", side_effect=["old", "new"]),
            self.assertRaisesRegex(ValueError, "uncommitted pin"),
        ):
            evidence.publication()

    def test_isolated_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for build in (root, root / "release/build"):
                path = build / "research/branches/report.json"
                path.parent.mkdir(parents=True)
                evidence.sidecar(path).touch()
            self.assertEqual(
                list(evidence.reports(root)), [root / "research/branches/report.json"]
            )
