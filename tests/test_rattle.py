"""The comparison diagnostics need no Rattle installation."""
import unittest

from tools.rattle import compare


class TestRattleEvidence(unittest.TestCase):
    def test_bad_transitions(self):
        # $80 XOR $80 sets both flags. The old W2 was low. PC wraps on page $3A.
        row = bytes.fromhex("20 80 3a ff 80 00 00 00")
        expected = bytes.fromhex("3a 01 00 01 01 00 00 01")
        compare(row, expected, expected)
        for field in (0, 1, 3, 4, 7):
            with self.subTest(field=field):
                actual = bytearray(expected)
                actual[field] ^= 1
                with self.assertRaisesRegex(ValueError, "record 1 20 80 3a ff"):
                    compare(row * 2, expected * 2, expected + actual)
        with self.assertRaisesRegex(ValueError, "byte counts"):
            compare(row, expected, expected[:-1])
