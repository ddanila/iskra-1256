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
