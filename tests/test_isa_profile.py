"""Instruction contexts in the functional model."""
import unittest

from tools.isa_profile import mode


class Profile(unittest.TestCase):
    def test_addressing(self):
        # The 58 and 68 groups override the normal indirect nibble forms.
        self.assertEqual(mode(0x5b, 0), "latched address")
        self.assertEqual(mode(0x69, 0), "small immediate")
        self.assertEqual(mode(0x89, 1), "register byte")
        self.assertEqual(mode(0x96, 7), "short low nibble")
        self.assertEqual(mode(0xac, 0), "page-zero indirect high nibble")
        self.assertEqual(mode(0xff, 2), "paged indirect byte")
        self.assertEqual(mode(0x36, 12), "decimal base 8 offset 4")

    def test_manual_fields(self):
        from tools.logic_manual import encodings
        labels = encodings()
        self.assertEqual(labels[0x1f], "ПВ")
        self.assertEqual(labels[0x31], "УСП")
        self.assertNotIn(0x39, labels)
        self.assertEqual(labels[0x57], "−МА")
        self.assertEqual(labels[0x58], "−К↑")
        self.assertEqual(labels[0x5f], "+К↑")
        self.assertEqual(labels[0xff], "↑(А)")
        self.assertEqual(mode(0x58, 1), "latched address after nonzero page")
