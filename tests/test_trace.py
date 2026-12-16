import unittest
from tools.rom_map import runs
from tools.boot_report import report


class TraceTests(unittest.TestCase):
    def test_samples(self):
        rows = [dict(edge=i, address=addr, data="ab", events=flags, rgm="ab",
                     reset=0, x1_30=1, phase=0, period=0, request=1,
                     status="budget" if i == 6 else "step")
                for i, (addr, flags) in enumerate([
                    ("01ff", "0"), ("01ff", "1"), ("0100", "2"), ("0100", "1"),
                    ("0101", "2"), ("01ab", "c"), ("01ab", "1")])]
        run, = runs(rows)
        self.assertEqual(run["captures"][1]["operand"]["address"], "0101")
        self.assertEqual(run["transfers"], [{"from": "0100", "to": "01ab", "edge": 6}])
        with self.assertRaises(ValueError):
            list(runs(rows[:-1]))

    def test_listing_masks_unknown_bits_and_counts_only_captures(self):
        capture = dict(address="0010", byte="21", edge=3,
                       operand=dict(address="0011", byte="01"),
                       p3_projection=dict(mode="1b", m2="fe", f="00", known="01"))
        run = dict(reset=1, x1_30=1, captures=[capture, dict(capture, edge=27)],
                   transfers=[], stop=dict(edge=28, status="budget"))
        lines, coverage = report([run])
        self.assertIn("F=???????0", lines[1])
        self.assertEqual(coverage[0]["visits"], {"0010": 2})
        self.assertEqual(coverage[0]["latch_values"], ["21"])
