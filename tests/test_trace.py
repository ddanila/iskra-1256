import unittest
from tools.rom_map import runs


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
