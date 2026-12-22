"""Small checks that do not require a closure, SAT solver or compiler build."""

import unittest
from unittest.mock import patch

from tools import trainer_symbolic_probe as probe
from tools import trainer_symbolic_slice as lift
from tools import trainer_symbolic_solver as solver


class TrainerSymbolic(unittest.TestCase):
    def test_fragment_domains(self):
        self.assertEqual(solver.inverse(0x1F3, 0x102), [255])
        self.assertEqual(solver.evaluate(0x1F3, 0, 255), (2, 3))
        self.assertEqual(solver.inverse(0x1F3, 0x1FA), [247])
        self.assertEqual(solver.inverse(0x53, 0x4B), [])
        self.assertEqual(solver.inverse(0x4E, 0x4B), list(range(64, 80)))
        self.assertEqual(solver.inverse(0x53, 0x3A), list(range(2, 256, 16)))
        self.assertEqual(solver.inverse(0x4E, 0x3A), [])
        self.assertEqual(solver.inverse(0x4E, 0x3A, 0xF3), list(range(16)))
        self.assertEqual(solver.inverse(0x1F3, 2), [])

    def test_legal_switches(self):
        self.assertEqual(len(set(lift.CONTACTS)), 214)
        self.assertNotIn(107, lift.CONTACTS)
        self.assertNotIn(235, lift.CONTACTS)

    @unittest.skipUnless(probe.ENGINE.exists(), "build trainer-symbolic-smoke")
    def test_snapshots_and_cold_slices(self):
        h = next(h for h in probe.keyboard.reviewed() if h["id"] == "0040")
        keys = h["contacts"]
        variants = []
        for code in ("2a", "02", "1c", "34"):
            k = keys.copy()
            k[62] = code
            variants.append((k, 3313781))
        variants.append((keys, 100))
        shared = probe.batch(89, variants)
        self.assertEqual(shared[1][2], 62)
        for row, item in zip(shared, variants, strict=True):
            cold = probe.batch(89, [item])[0]
            self.assertEqual(row[:2] + row[3:], cold[:2] + cold[3:])
        record = [64, "control", *shared[0][3][64]]
        with patch.object(
            probe, "cases", return_value={"control": (keys, 3313780, True)}
        ):
            t = probe.trace(89, record)
        self.assertIn(63, t["keyboard"])
        for (k, _), row in zip(variants[:-1], shared[:-1], strict=True):
            predicted = lift.predict(t["nodes"], {63: int(k[62], 16)})
            self.assertIn(predicted, row[3])
        self.assertTrue(all(n < record[2] for n in t["frontier"]))
