import csv
from pathlib import Path
import unittest

from tools.signals import check


class SignalTests(unittest.TestCase):
    def setUp(self):
        with (Path(__file__).resolve().parents[1] / "docs/signals.csv").open() as f:
            self.rows = {r["signal"]: r for r in csv.DictReader(f)}

    def test_conflicting_output(self):
        self.rows["ap_write"]["driver"] = self.rows["ap_up"]["driver"]
        with self.assertRaisesRegex(ValueError, "reused"):
            check(self.rows.values())

    def test_missing_decoder_input(self):
        self.rows["period0"]["receivers"] = "X8:11/211"
        with self.assertRaisesRegex(ValueError, "timing bus mismatch on P5"):
            check(self.rows.values())

    def test_group_a_must_reach_p4(self):
        self.rows["group_a"]["receivers"] = "X11:44/23"
        with self.assertRaisesRegex(ValueError, "data route"):
            check(self.rows.values())

    def test_missing_arithmetic_input(self):
        del self.rows["p4_123"]
        with self.assertRaisesRegex(ValueError, "arithmetic route"):
            check(self.rows.values())

    def test_reversed_timing_route(self):
        wire = self.rows["inhibit"]
        driver, *rest = wire["receivers"].split()
        wire["receivers"] = " ".join([wire["driver"], *rest])
        wire["driver"] = driver
        with self.assertRaisesRegex(ValueError, "drivers"):
            check(self.rows.values())
