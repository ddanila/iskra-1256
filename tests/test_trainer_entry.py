"""Entry and exit constraints on small, independently checked images."""

import subprocess
import unittest

from tools import trainer_context as ctx
from tools import trainer_entry as entry
from tools.trainer_rom import SIZE, rom


class TrainerEntry(unittest.TestCase):
    def test_return_preserves_specific_edge(self):
        image = bytearray([0x3B]) * SIZE
        # Branch on unknown RAM. One caller jumps to the shared alias RET
        # with ACC=1. The other calls it directly with ACC=2.
        image[:14] = bytes.fromhex("24 31 20 00 2d 10 23 01 00 20 30 00 40 40")
        image[16:21] = bytes.fromhex("23 02 00 22 3b")
        image[32:35] = bytes.fromhex("2f 22 33")
        states, exits, roles = ctx.solve(image)
        self.assertEqual(entry.mask(states[34, 0]), 6)
        self.assertEqual(entry.mask(states[20, 0]), 4)
        self.assertEqual(entry.mask(exits[32, 0]), 2)
        self.assertEqual(entry.reader_masks(image, states)[10], 2)
        self.assertEqual(roles[12:14], bytes((0, 4)))
        edges = entry.graph(image, states, exits)
        self.assertEqual(edges[10][0][:5], (8, 0, 0, "return", "0x2"))
        if not ctx.CHECK.exists():
            self.skipTest("build trainer-rom-smoke first")

        def accepted():
            return (
                subprocess.run(
                    [ctx.CHECK],
                    input=image + ctx.encode(states, exits, roles),
                    capture_output=True,
                    check=False,
                ).returncode
                == 0
            )

        self.assertTrue(accepted())
        original = exits.pop((32, 0))
        self.assertFalse(accepted())
        exits[32, 0] = original
        roles[13] = 0
        self.assertFalse(accepted())

    def test_pointer_alias_keeps_both_pages(self):
        mem = ctx.write(ctx.TOP, 24, 0, 1 << 24)
        mem = ctx.write(mem, 25, 0, 1 << 7)
        after = ctx.indirect_store(mem, 24, 1, 1 << 9)
        self.assertEqual(ctx.read(after, 24, 0), (1 << 24) | (1 << 25))
        self.assertEqual(ctx.read(after, 25, 0), 1 << 7)

    def test_changed_grammar_rejected(self):
        image = bytearray(rom())
        self.assertEqual(entry.local(image), [0, 1, 2, 3, 5])
        image[0x23B4] = 0xF5
        with self.assertRaises(ValueError):
            entry.local(image)
