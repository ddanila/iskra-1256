"""Proof bookkeeping and false-pass regressions, without solver dependencies."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools import rtl_formal as rtl


def checks(task):
    names = {"toolchain"}
    rtl.suite(task, lambda name, *args: names.add(name))
    return {key: {"status": "passed", "method": "fixture"} for key in names}


class RTLFormal(unittest.TestCase):
    def test_scopes(self):
        positive = checks("ci")
        full = checks("all")
        self.assertTrue(
            {"memory", "board", "timing", "capture", "decimal", "zero", "edges", "ram", *rtl.TOPS}
            <= positive.keys()
        )
        self.assertTrue(all(name.startswith("reject-") for name in full.keys() - positive.keys()))
        self.assertTrue({"reject-" + name for name in rtl.FAULTS} <= full.keys())
        self.assertFalse(any(name.startswith("reject-") for name in positive))

    def test_index_filters_stale_failed_and_partial(self):
        identity = {"iskra": "head", "hashes": {"file": "good"}}
        with (
            TemporaryDirectory() as d,
            patch.object(rtl, "OUT", Path(d)),
            patch.object(rtl, "identity", return_value=identity),
        ):
            path = Path(d) / "report.json"
            self.assertIsNone(rtl.index("head"))
            report = dict(identity, task="ci", status="passed", checks=checks("ci"))
            path.write_text(json.dumps(report))
            self.assertIn("ram", rtl.index("head")["checks"])
            self.assertIsNone(rtl.index("other"))
            self.assertFalse(rtl.current(dict(report, hashes={})))
            report["checks"]["memory"]["status"] = "failed"
            self.assertFalse(rtl.current(report))
            del report["checks"]["memory"]
            self.assertFalse(rtl.current(report))
            path.write_text(json.dumps(dict(report, task="sva", checks=checks("sva"))))
            self.assertIsNone(rtl.index("head"))

    def test_failed_proof_requires_right_counterexample(self):
        for log in [
            "Status: FAILED",
            "Assert failed in top: wrong\nStatus: FAILED",
            "Assert failed in top: expected\nStatus: UNKNOWN",
        ]:
            with patch.object(rtl, "run", return_value=log), self.assertRaises(ValueError):
                rtl.prove(Path("example"), "bmc", 8, "expected")

    def test_projection_guard(self):
        for bad in ["", "aa"]:
            with self.assertRaises(ValueError):
                rtl.replace(bad, "a", "b")
        for group, old, new, prop in rtl.FAULTS.values():
            view = rtl.monitors()[group][1]
            self.assertIn(prop + ": assert", view)
            self.assertNotEqual(view, rtl.replace(view, old, new))
