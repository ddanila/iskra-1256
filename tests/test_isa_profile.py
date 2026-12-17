"""Instruction contexts in the functional model."""
import unittest

from tools.isa_profile import mode


class Profile(unittest.TestCase):
    def test_addressing(self):
        # The 58 and 68 groups override the normal indirect nibble forms.
        self.assertEqual(mode(0x5b, 1), "latched address")
        self.assertEqual(mode(0x69, 0), "small immediate")
        self.assertEqual(mode(0x89, 1), "register byte")
        self.assertEqual(mode(0x96, 7), "short low nibble")
        self.assertEqual(mode(0xac, 0), "page-zero indirect high nibble")
        self.assertEqual(mode(0xff, 2), "paged indirect byte")
        self.assertEqual(mode(0x36, 12), "decimal base 8 offset 4")
