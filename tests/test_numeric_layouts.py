"""Known ROM writes and failure cases for the two short decimal layouts."""

import unittest
from decimal import Decimal as D

from tools.interpreters import descriptor_path
from tools.numerics import decode, pack, references


class Layouts(unittest.TestCase):
    def test_examples(self):
        for text, native, trainer in (
            ("0", "4000000000", "00000040"),
            ("12", "0100000012", "12000001"),
            ("123.45", "0200503412", "12345002"),
            ("-6", "8000000060", "60000080"),
            ("0.01", "7e00000010", "1000007e"),
        ):
            for image, raw in (("trainer", trainer), ("p7", native)):
                self.assertEqual(decode(image, bytes.fromhex(raw)), D(text))
                self.assertEqual(pack(image, D(text)), bytes.fromhex(raw))

    def test_shared_exponent_code(self):
        for text, raw in [
            ("-0", "000000c0"),
            ("1e-64", "10000040"),
            ("-1e-64", "100000c0"),
        ]:
            value = decode("trainer", bytes.fromhex(raw))
            self.assertEqual(value, D(text))
            self.assertEqual(pack("trainer", value).hex(), raw)
        with self.assertRaises(ValueError):
            decode("p7", bytes.fromhex("4000000010"))

    def test_signed_exponents(self):
        for exp in range(-63, 64):
            for image in ("p7", "trainer"):
                for sign in (-1, 1):
                    v = D(sign).scaleb(exp)
                    self.assertEqual(decode(image, pack(image, v)), v)

    def test_reject_ambiguous_numbers(self):
        for bad in ("NaN", "1E64", "1E-65", "1234567"):
            with self.assertRaises(ValueError):
                pack("trainer", D(bad))
        for bad in (
            "00000000",
            "000000c1",
            "12ff3401",
            "0f345640",
            "123456",
            "00123480",
        ):
            with self.assertRaises(ValueError):
                decode("trainer", bytes.fromhex(bad))

    def test_reference_values(self):
        self.assertEqual(
            {i: round(v, 8) for i, v in references().items()},
            {
                17: D("-.87776016"),
                19: D(".02859567"),
                231: D(".42350133"),
                278: D(".06603957"),
                359: D(".00508159"),
            },
        )

    def test_independent_action_bits(self):
        self.assertEqual(descriptor_path(0x80), "dispatch action")
        self.assertEqual(descriptor_path(0x90), "Read argument, then dispatch action")
        self.assertEqual(descriptor_path(0xA0), "check depth")
        self.assertEqual(descriptor_path(0xBF), "Read argument, then check depth")
        self.assertNotEqual(descriptor_path(0x1F), descriptor_path(0x20))
