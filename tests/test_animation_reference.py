"""Known packet sizes for the BBC-style comparison."""

import unittest
from tools.animation_reference import H, W, packet


class PacketSizes(unittest.TestCase):
    def test_choice(self):
        blank = b" " * (W * H)
        self.assertEqual(packet(blank, blank), ("repeat", 1))
        self.assertEqual(packet(blank, b"v" + blank[1:]), ("edits", 3))
        self.assertEqual(packet(blank, b"v" * W + blank[W:]), ("rows", 1 + H))
        self.assertEqual(packet(blank, b"+" * len(blank)), ("rows", 1 + W * H))
        self.assertEqual(packet(bytes(len(blank)), blank), ("rows", 1 + H))
        with self.assertRaises(ValueError):
            packet(blank, b"?" + blank[1:])
