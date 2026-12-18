"""Small independent checks on the W2 experiment, without generated reports."""

import unittest
from unittest.mock import patch

from tools.w2 import agreement, analyze, oracle, powers, semantic, writes


class PowerTest(unittest.TestCase):
    def test_integer_contract(self):
        for base, exponent, result in [
            (1, -2, 1),
            (-1, -3, -1),
            (-2, -3, 0),
            (2, -3, 0),
            (0, 0, "domain"),
            (0, -1, "domain"),
            (0, 1, 0),
        ]:
            self.assertEqual(oracle({"lang": "f", "x": base, "y": exponent}), result)
        self.assertEqual(oracle({"lang": "a", "x": 2, "y": -3}), 0.125)
        self.assertTrue(agreement("!0004 D-RUN\n A=0.125000E+00", 0.125))
        self.assertTrue(agreement("!0115 ERROR", "domain"))
        self.assertFalse(agreement("0.0", "domain"))
        self.assertFalse(agreement("!0115 ERROR", 0))

    def test_grid(self):
        rows = list(powers())
        self.assertEqual(len({r["id"] for r in rows}), len(rows))
        for lang in "af":
            self.assertEqual(
                {(r["x"], r["y"]) for r in rows if r["lang"] == lang and "x" in r},
                {(a, b) for a in range(-10, 11) for b in range(-10, 11)},
            )
        self.assertTrue(all(r["contacts"] for r in rows))

    def test_dataflow(self):
        # Page-wrapped XOR, CALL, BANK, RET, BW2, followed by a flag overwrite.
        rom = bytearray(16384)
        ops = {255: 32, 1: 0, 80: 49, 81: 59, 3: 46, 5: 35, 7: 46}
        for pc, op in ops.items():
            rom[pc] = op
        rom[4] = 5
        with patch(
            "tools.recovery.load",
            return_value={
                "rom": rom,
                "decoded": ops,
                "edges": {1: {80}, 81: set()},
                "details": {81: {"E": [[3]]}},
            },
        ):
            self.assertEqual(analyze("trainer")["pairs"], [[255, 3]])
            rom[80] = 40
            self.assertEqual(analyze("trainer")["pairs"], [])
        self.assertTrue(writes(semantic(0x3D)))
        self.assertFalse(writes(semantic(0x39)))
