"""Cross-check source-derived timings and baseline comparisons."""

import unittest
from copy import deepcopy

from tools.interactive.corpus import BASELINE, collect, compare, summary


class Corpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = collect()
        compare(cls.rows, BASELINE)

    def test_execution(self):
        for key, row in self.rows.items():
            with self.subTest(case=key):
                for engine in ("p7", "resident", "native"):
                    self.assertGreater(row[engine]["instructions"], 0)
                    self.assertGreater(row[engine]["ticks"], 0)
                vm = row["resident"]
                self.assertEqual(sum(vm["routineTicks"].values()), vm["ticks"])
                self.assertEqual(vm["opCounts"]["halt"], 1)
                self.assertGreater(vm["lineChecks"], 0)
                self.assertLessEqual(vm["lineChecks"], vm["routineTicks"]["vm_line"])
        self.assertEqual(self.rows["cross-1"]["expected"], [-14, 0, 7])
        self.assertEqual(self.rows["table-1"]["expected"], list(range(1, 31)))

    def test_baseline(self):
        rows = deepcopy(self.rows)
        rows["lcm-1"]["resident"]["ticks"] *= 100
        self.assertTrue(any("lcm-1 resident" in s for s in compare(rows, BASELINE)))
        rows["lcm-1"]["fixture"] = "different"
        with self.assertRaisesRegex(ValueError, "changed workload"):
            compare(rows, BASELINE)
        del rows["lcm-1"]
        with self.assertRaisesRegex(ValueError, "case set"):
            compare(rows, BASELINE)

    def test_equal_kernel_weights(self):
        rows = deepcopy({k: self.rows[k] for k in ("divisor-1", "divisor-2", "lcm-1")})
        for row in rows.values():
            row["p7"]["ticks"] = row["resident"]["ticks"] * (
                4 if row["kernel"] == "lcm" else 1
            )
        self.assertAlmostEqual(summary(rows)["p7Speedup"], 2)
