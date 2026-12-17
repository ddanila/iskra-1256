import tempfile
import unittest
from pathlib import Path

from tools.p7 import A6, DUMPS, START, END, SIZE, reconstruct, sparse, merge


class P7(unittest.TestCase):
    def setUp(self):
        self.cut = (DUMPS / "p7-utp-cut.bin").read_bytes()
        self.first = (DUMPS / "p7-utp.bin").read_bytes()

    def test_pinned_reads(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            result = reconstruct(out)
            first, cut = result["acquisitions"]
            self.assertEqual(first["differingPairs"], 0)
            self.assertEqual(cut["bySelection"]["2000"], 0)
            self.assertEqual(sum(bool(n) for n in cut["bySelection"].values()), 15)
            self.assertEqual(cut["differingPairs"], result["changed_outside_d6"])
            self.assertEqual(result["changed_outside_d6"], 7576)
            self.assertEqual(result["low_high"], [20, 2])
            self.assertEqual(result["controls_correct"], 29)
            self.assertFalse((out / "candidate.bin").exists())
            for label, half in (("low", 0), ("high", A6)):
                lines = (out / (label + ".hex")).read_text().splitlines()
                self.assertEqual(lines.pop(), ":00000001FF")
                data = {}
                for line in lines:
                    row = bytes.fromhex(line[1:])
                    self.assertEqual(sum(row) % 256, 0)
                    self.assertEqual(row[0], len(row)-5)
                    base = int.from_bytes(row[1:3], "big")
                    data.update(enumerate(row[4:-1], base))
                self.assertEqual(len(data), SIZE-512)
                self.assertEqual(data, sparse(self.cut, self.first, half))
                for i in range(SIZE):
                    source = (i & ~A6) | half if START <= i < END else i
                    self.assertEqual(data[source], self.cut[i])
                    self.assertEqual(data[source if START <= i < END else i & ~A6],
                                     self.first[i])

    def test_donors(self):
        for half in (0, A6):
            donor = bytes(b ^ 255 if START <= i < END and i & A6 != half else b
                          for i, b in enumerate(self.cut))
            for read in (donor, donor[START:END]):
                self.assertEqual(merge(self.cut, read), (donor, half))
        for read in (self.cut, self.first, donor[1:], bytes(1024),
                     bytes([donor[0] ^ 1]) + donor[1:]):
            with self.assertRaises(ValueError):
                merge(self.cut, read)
        with self.assertRaises(ValueError):
            sparse(self.cut, donor, 0)
        with self.assertRaises(ValueError):
            sparse(donor, self.first, 0)

    def test_no_stale_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            donor = out / "chip"
            chip = bytearray(self.cut[START:END])
            chip[0] ^= 1
            with self.assertRaises(ValueError):
                merge(self.cut, bytes(chip))
            for i in range(128, 1024, 128):
                chip[i] ^= 1
            donor.write_bytes(chip)
            self.assertEqual(reconstruct(out, donor)["surviving_a6"], 1)
            full = out / "candidate.bin"
            self.assertEqual(full.read_bytes()[START:END], chip)
            with self.assertRaises(ValueError):
                reconstruct(out, full)
            self.assertTrue(full.exists())
            donor.write_bytes(self.cut)
            with self.assertRaises(ValueError):
                reconstruct(out, donor)
            self.assertFalse(full.exists())


class Evidence(unittest.TestCase):
    def test_equal_bits_are_not_address_confirmation(self):
        from tools.functional import image
        from tools.p7_evidence import rows

        cut = (DUMPS / "p7-utp-cut.bin").read_bytes()
        first = (DUMPS / "p7-utp.bin").read_bytes()
        data = list(rows(first, cut, *image()))
        self.assertEqual(len(data), SIZE)
        for pc, row in enumerate(data):
            self.assertEqual(int(row["raw_equal_bits"], 16), 255 ^ cut[pc] ^ first[pc])
            if START <= pc < END and pc & A6:
                self.assertEqual(row["raw_equal_bits"], "FF")
                self.assertIn(row["source"], ("reconstruction", "unknown"))
                self.assertEqual(row["emulator"] == "", row["source"] == "unknown")
                self.assertEqual(int(row["placement_swapped"], 16), cut[pc ^ A6])
            elif pc & A6:
                self.assertEqual(row["source"], "cut only")
