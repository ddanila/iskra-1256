"""The 1986 examples must remain independent of emulator-generated expectations."""

import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools import archive
from tools.trainer_catalog import manual_programs
from tools.trainer_manual import RUN, STOP, probes, validate


class ManualTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.probes = probes()
        cls.by_name = {p.name: p for p in cls.probes}

    def test_inventory(self):
        rows = [{"name": p.name, "section": p.section} for p in self.probes]
        rows.append({"name": "cold-load", "section": "18.12"})
        validate(rows)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            validate(rows + rows[:1])
        with self.assertRaisesRegex(ValueError, "incomplete"):
            validate(rows[:-1])
        for group, count in (
            ("read", 6),
            ("format", 3),
            ("statement", 3),
            ("write", 7),
        ):
            for number in range(1, count + 1):
                name = f"{group}-{number}"
                self.assertIn(name if name != "write-5" else "write-5-0", self.by_name)

    def test_catalog(self):
        programs = manual_programs()
        self.assertEqual(len(programs), 5)
        for item in programs:
            p = self.by_name[item["id"].removeprefix("f86-")]
            self.assertEqual(p.stream(), item["contacts"])
            self.assertEqual(2, p.keys.count("$"))
        self.assertIn("reset", self.by_name["reset"].stream())
        self.assertEqual("52@6000", self.by_name["pause"].stream()[-1])

    def test_preserve_spaces_and_devices(self):
        p = self.by_name["write-2"]
        body = RUN + "\r\n    $$$$  0.3451100E+03\r\n" + STOP
        p.verify(body, "")
        for changed in [
            body.replace("  0.", " 0."),
            body.replace("$", "*"),
            body + STOP,
            body.replace("\r", ""),
        ]:
            with self.assertRaises(ValueError):
                p.verify(changed, "")
        with self.assertRaises(ValueError):
            p.verify(body, "unexpected paper")
        with self.assertRaises(ValueError):
            self.by_name["printer"].verify(RUN + "\r\n" + STOP, "")

    def test_documented_difference_is_not_silently_normalized(self):
        p = self.by_name["write-4"]
        self.assertTrue(p.reference.endswith("789.602"))
        with self.assertRaises(ValueError):
            p.verify(RUN + "\r\n" + p.reference + "\r\n" + STOP, "")
        with self.assertRaises(ValueError):
            replace(self.by_name["root"], reference="3").verify(
                RUN + "\r\n   1.41456   0.00098  11\r\n" + STOP, ""
            )

    def test_changed_edition(self):
        with TemporaryDirectory() as folder, patch.object(archive, "OUT", Path(folder)):
            (Path(folder) / "fortran-1986.pdf").write_bytes(b"%PDF-wrong scan")
            with self.assertRaisesRegex(SystemExit, "Unexpected digest"):
                archive.fortran_manual()
