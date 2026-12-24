"""Small deterministic ICV3 regressions without film or multimedia dependencies."""

from collections import Counter
import unittest
from tools import cinema as c


class Cinema(unittest.TestCase):
    def test_positions(self):
        for w, h in ((32, 8), (48, 10), (64, 16)):
            blank = b" " * (w * h)
            for i in range(w * h):
                frame = blank[:i] + b"v" + blank[i + 1 :]
                records = [
                    c.record(None, blank, w, h, c.ALL, Counter()),
                    c.record(blank, frame, w, h, c.ALL, Counter()),
                ]
                tape, _, _ = c.serialize(records, w, h, 10)
                self.assertEqual(list(c.decode(tape)), [blank, frame])

    def test_invalid(self):
        for body in (
            b"\0",
            b"\1",
            b"\2\0\0",
            b"\3\1\1\1",
            b"\4\0",
            b"\5",
            b"\2\xff\0" + bytes([33]) * 8,
        ):
            with self.assertRaises(ValueError):
                list(c.decode(c.serialize([body], 32, 8, 8)[0]))
        first = b"\2\xff\0" + bytes([32]) * 8
        for bad in (
            b"\2\x80\0\x82\x20",
            b"\2\x80\0\x9f\x1f\2AA",
            b"\3\1\0\1",
            b"\4\1" + b" " * 16 + b"\3\1\0\1",
        ):
            with self.assertRaises(ValueError):
                list(c.decode(c.serialize([first, bad], 32, 8, 8)[0]))
        data, _, size = c.serialize([first], 32, 8, 8)
        for i in range(size):
            with self.assertRaises(ValueError):
                list(c.decode(data[:i]))
        data[-1] = 1
        with self.assertRaises(ValueError):
            list(c.decode(data))

    def test_modes(self):
        for w, h in ((32, 8), (48, 10), (64, 16)):
            blank = b" " * (w * h)
            dense = b"v " * (w * h // 2)
            glyphs = b"+" * len(blank)
            f = [blank, blank, b"v" * len(blank), dense, glyphs, b"j" + glyphs[1:]]
            result = c.build(f, w, h, 5, kib=8)
            for mode in ("packed", "hold", "invert", "span"):
                self.assertGreater(result["rows"][mode], 0)

    def test_tiles(self):
        f = [
            bytes(32 + ((x // 4 + y // 4 + i) % 4) for y in range(8) for x in range(32))
            for i in range(6)
        ]
        self.assertTrue(
            c.build(f, 32, 8, 5, [3], kib=8, limit=16, scene=True)["rows"]["tiles"]
        )
