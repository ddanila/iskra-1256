"""Keep native evidence independent of browser artifacts."""

import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from tools import export_audit


class ResearchBuild(unittest.TestCase):
    def test_native_targets(self):
        plan = subprocess.check_output(
            [
                "make",
                "-n",
                "firmware-search",
                "firmware-reader",
                "p7-audit-report",
                "cpu-accuracy-report",
                "convergence-report",
            ],
            text=True,
        )
        self.assertIn("tools/workloads.py --restored", plan)
        for browser_step in (
            "tools/browser.py",
            "check-recovery.mjs",
            "check-audit.mjs",
            "tools.export_audit",
        ):
            self.assertNotIn(browser_step, plan)

    def test_catalog_ignores_goal_order(self):
        for goals in (
            ["p7-audit-report", "firmware-search"],
            ["firmware-search", "p7-audit-report"],
        ):
            plan = subprocess.check_output(["make", "-n", *goals], text=True)
            self.assertIn("tools/workloads.py --restored", plan)
        plan = subprocess.check_output(["make", "-n", "p7-audit-report"], text=True)
        self.assertNotIn("--restored", plan)

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.build = Path(folder.name)
        self.browser = self.build / "browser"
        self.browser.mkdir()
        module = b"example"
        self.digest = hashlib.sha256(module).hexdigest()
        catalog = {"programs": [], "trainer": {"programs": []}}
        (self.build / "workloads.json").write_text(json.dumps(catalog))
        self.revisions = {"research": "rev", "core": "c", "hardware": "h"}
        manifest = {
            **catalog,
            **self.revisions,
            "sha256": self.digest,
            "experimental": 1,
            "unresolved": 0,
        }
        (self.browser / "machine.json").write_text(json.dumps(manifest))
        (self.browser / "iskra.wasm").write_bytes(module)

    def test_firmware_export(self):
        audit = self.build / "firmware-audit"
        audit.mkdir()
        for image in ("p7", "trainer"):
            evidence = {
                "image": image,
                "revision": "rev",
                "discoveries": [{"id": "test"}],
            }
            (audit / f"{image}.json").write_text(json.dumps(evidence))
        export_audit.export("firmware", self.build)
        for image in ("p7", "trainer"):
            data = json.loads((self.browser / f"roles-{image}.json").read_text())
            self.assertEqual(data.pop("wasm"), self.digest)
            self.assertEqual(data, json.loads((audit / f"{image}.json").read_text()))
        evidence["revision"] = "stale"
        (audit / "trainer.json").write_text(json.dumps(evidence))
        with self.assertRaisesRegex(ValueError, "revision"):
            export_audit.export("firmware", self.build)
        (self.browser / "iskra.wasm").write_bytes(b"other")
        with self.assertRaisesRegex(ValueError, "digest"):
            export_audit.export("firmware", self.build)

    def test_p7_export(self):
        path = self.build / "p7/audit/p7-audit.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(self.revisions))
        export_audit.export("p7", self.build)
        result = json.loads((self.browser / path.name).read_text())
        self.assertEqual(result["wasm"], self.digest)
        self.assertNotIn("wasm", json.loads(path.read_text()))

    def test_accuracy_export(self):
        path = self.build / "accuracy/accuracy.json"
        path.parent.mkdir()
        coverage = {"experimental": 1, "holes": 0}
        path.write_text(json.dumps({**self.revisions, "coverage": coverage}))
        export_audit.export("accuracy", self.build)
        result = json.loads((self.browser / path.name).read_text())
        self.assertEqual(result["sha256"], self.digest)
        self.assertNotIn("sha256", json.loads(path.read_text()))
        (self.build / "workloads.json").write_text('{"programs":[1],"trainer":{}}')
        with self.assertRaisesRegex(ValueError, "workloads"):
            export_audit.export("accuracy", self.build)
