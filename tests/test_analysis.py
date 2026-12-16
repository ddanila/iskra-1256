import unittest

from tools.archive import normalized
from tools.rom import analyze, assemble, compare, local_mirrors, permutation


class Analysis(unittest.TestCase):
    def test_forced_line(self):
        good = bytes(range(128))
        for bit in (0, 3, 6):
            for level in (0, 1):
                bad = bytes(good[(i & ~(1 << bit)) | (level << bit)] for i in range(128))
                self.assertEqual(compare(good, bad)["reproduced_by"], [f"A{bit}={level}"])
                self.assertEqual(analyze(bad, 0)["mirrored"], [bit])

    def test_selection_mirror(self):
        clean = bytes((n ^ (n >> 8)) & 255 for n in range(1024))
        stuck = bytes(clean[n & ~64] for n in range(1024))
        self.assertEqual(local_mirrors(clean + stuck, 0x400),
                         [dict(start=0x800, end=0xc00, bit=6, distinct=len(set(stuck)))])
        self.assertFalse(local_mirrors(clean))
        with self.assertRaises(ValueError):
            local_mirrors(stuck[:-1])

    def test_equal_or_corrupt(self):
        self.assertEqual(compare(b"abc", b"abc")["differences"], 0)
        self.assertFalse(compare(b"abcd", b"abce")["reproduced_by"])
        with self.assertRaises(ValueError):
            compare(b"ab", b"a")

    def test_contiguous(self):
        self.assertEqual(assemble([(0, 1, b"a"), (1, 1, b"b")], 2), b"ab")
        for parts in ([(0, 2, b"a")], [(1, 1, b"a")], [(0, 1, b"a")],
                      [(0, 1, b"a"), (0, 1, b"b")]):
            with self.assertRaises(ValueError):
                assemble(parts, 2)

    def test_bit_order(self):
        f = permutation("2,0,1", 3)
        self.assertEqual([f(1), f(2), f(4)], [2, 4, 1])
        with self.assertRaises(ValueError):
            permutation("0,0,2", 3)

    def test_ocr_spacing(self):
        self.assertIn(normalized("СчАП"), normalized("+1 В СЧ АП"))


if __name__ == "__main__":
    unittest.main()
