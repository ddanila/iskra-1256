import unittest

from tools.trainer_fuzz_probe import pack, probe


class TrainerProbeTest(unittest.TestCase):
    def test_prefix_rollback_and_known_features(self):
        runs = [{"contacts": keys} for keys in (["24", "4d"], ["24", "2e"], ["24"])]
        cold = [probe([run])[0] for run in runs]
        warm = probe(runs)
        self.assertEqual([r["shared"] for r in warm], [0, 1, 1])
        for row, expected in zip(warm, cold, strict=True):
            self.assertEqual(dict(row, shared=0), expected)
        seen = set()
        for row, expected in zip(probe(runs, aggregate=True), cold, strict=True):
            self.assertEqual(set(row["features"]), expected["features"].keys() - seen)
            seen.update(row["features"])
        self.assertTrue(seen)
        self.assertFalse(any(row["features"] for row in probe(runs, pack(seen))))
