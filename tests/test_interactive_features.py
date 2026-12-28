"""Run every П7 feature beside its FAST Interactive form."""

import unittest

from tools.interactive.features import collect, report


class Features(unittest.TestCase):
    def test_pairs(self):
        # collect() compares each printed answer on both ROMs.
        rows = list(collect())
        pairs = [r for r in rows if "fast" in r]
        self.assertTrue(pairs)
        for row in rows:
            f = row["feature"]
            with self.subTest(feature=f.name):
                self.assertGreater(row["usage"][0], 0, "no listing uses it")
                self.assertNotEqual(bool(f.fast), bool(f.lacks))
        for row in pairs:
            self.assertGreater(row["fast"], 0)
            self.assertGreater(row["p7"], 0)
        self.assertIn("Print a text", report(rows))


if __name__ == "__main__":
    unittest.main()
