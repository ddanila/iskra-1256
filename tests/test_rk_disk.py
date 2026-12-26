"""Build RK images by the rules in ISKRA.Q and read them back."""

import unittest

from tools.rk_disk import SECTOR, SECTORS, files


def write(image, entry, first, n, name, data):
    """Follow lines 8210-8275 of ISKRA.Q."""
    last = first + n // SECTOR - (n % SECTOR == 0)
    room = (last - first + 1) * SECTOR
    stored = data[: n + 1][:room].ljust(room, b"\0")
    image[(first - 1) * SECTOR : last * SECTOR] = stored
    fields = b"".join(v.to_bytes(2, "big") for v in (first, last, n))
    image[(entry - 1) * 16 : entry * 16] = fields + name.ljust(10, b".")


class RkDisk(unittest.TestCase):
    def setUp(self):
        self.image = bytearray((bytes(6) + b"." * 10) * 256)
        self.image += bytes(SECTORS * SECTOR - len(self.image))

    def test_round_trip(self):
        data = bytes(range(256)) * 2
        write(self.image, 1, 33, 511, b"PROG", data)
        # An unused entry does not hide a later file. N = 256 loses a byte.
        write(self.image, 9, 37, 256, b"../X", data)
        found = list(files(bytes(self.image)))
        self.assertEqual(
            [f[:5] for f in found],
            [
                (1, "PROG", 33, 36, 511),
                (9, "../X", 37, 38, 256),
            ],
        )
        self.assertEqual(found[0][5], data)
        self.assertEqual(found[1][5], data[:256])

    def test_rejects(self):
        self.assertEqual(list(files(bytes(self.image))), [])
        with self.assertRaises(ValueError):
            list(files(bytes(self.image[:-1])))
        self.image[:4] = b"\xff\xff\xff\xff"
        with self.assertRaises(ValueError):
            list(files(bytes(self.image)))


if __name__ == "__main__":
    unittest.main()
