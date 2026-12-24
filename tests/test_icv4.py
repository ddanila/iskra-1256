"""Binary row format and guest execution without multimedia dependencies."""

from io import BytesIO
from itertools import combinations
import unittest
from tools import icv4 as c
from tools.video_outer import Outer


class Compact(unittest.TestCase):
    def test_local_file(self):
        import hashlib
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from tools.local_video import bundle

        with TemporaryDirectory() as name:
            folder = Path(name)
            c.build([b" " * 1024, b"v" * 1024], 64, 16, 9, folder)
            data = bundle(folder)
            self.assertEqual(data[:13], b"IVLOCAL1\x09\x02\0\0\0")
            self.assertEqual(data[13:16397], (folder / "player.rom").read_bytes())
            self.assertEqual(data[16397:-32], (folder / "movie.tap").read_bytes())
            self.assertEqual(hashlib.sha256(data[:-32]).digest(), data[-32:])
            (folder / "movie.tap").write_bytes(bytes(256))
            with self.assertRaisesRegex(ValueError, "changed movie.tap"):
                bundle(folder)

    def test_positions(self):
        for w, _ in c.SHAPES:
            for n in range(4):
                for pos in combinations(range(1, w), n):
                    for light in (0, 1):
                        row = b"".join(
                            bytes([118 if (i + light) % 2 else 32]) * (b - a)
                            for i, (a, b) in enumerate(zip((0, *pos), (*pos, w)))
                        )
                        packet = BytesIO(c.edges(row, pos))
                        self.assertEqual(
                            c.readrow(packet.read, w, None, None, None), row
                        )
                        self.assertFalse(packet.read())

    def test_bad(self):
        data, _, size, _ = c.encode([b" " * 256], 32, 8, 8)
        for i in range(size):
            with self.assertRaises(ValueError):
                list(c.decode(data[:i]))
        for p, v in [
            (8, 255),
            (10, 0),
            (12, 1),
            (13, 179),
            (13, 190),
            (13, 191),
            (13, 224),
            (-1, 1),
        ]:
            bad = data.copy()
            bad[p] = v
            with self.assertRaises(ValueError):
                list(c.decode(bad))
        for packet in (
            [191],
            [190],
            [224],
            [187, 30, 3],
            [180, 2, 2],
            [128, 1],
            [32],
            [170, 1, 3, 4, 4, 5],
        ):
            with self.assertRaises(ValueError):
                c.readrow(BytesIO(bytes(packet)).read, 32, b" " * 32, None, b"")
        with self.assertRaises(ValueError):
            c.encode([b"+" * 256], 32, 8, 8)

    def test_guest(self):
        for w, h in c.SHAPES:
            rows = [
                bytes(118 if (x % 5 < 2) ^ (y % 2) else 32 for x in range(w))
                for y in range(h)
            ]
            f = b"".join(rows)
            frames = [f, f, bytes(x ^ 86 for x in f), f]
            for i, op in enumerate(
                ("left", "right", "below", "above", "toggle", "edits", "xor"), 1
            ):
                row = rows[i]
                if op == "left":
                    row = row[1:] + row[:1]
                elif op == "right":
                    row = row[-1:] + row[:-1]
                elif op == "below":
                    row = rows[i + 1] if i + 1 < h else rows[0]
                elif op == "above":
                    i = 2
                    row = rows[i - 1]
                else:
                    indices = {"toggle": [w - 1], "edits": [0, 9], "xor": range(4, 17)}[
                        op
                    ]
                    row = bytes(
                        v ^ 86 if j in indices else v for j, v in enumerate(row)
                    )
                rows[i] = row
                frames.append(b"".join(rows))
            for light in (0, 1):
                frames.append(
                    b"".join(
                        bytes(
                            118 if (min(x, y % 9) + light) % 2 else 32 for x in range(w)
                        )
                        for y in range(h)
                    )
                )
            report = c.build(
                frames, w, h, 5, kib=8, cuts=(len(frames) - 2, len(frames) - 1)
            )
            for mode in (
                "edges",
                "packed",
                "hold",
                "inverse",
                "toggle",
                "edits",
                "xor",
                "shift",
                "above",
                "below",
            ):
                self.assertGreater(report["rows"][mode], 0, mode)

    def test_overflow(self):
        # Force every row to be independently packed, without repeated rows.
        rows = b" v" * 32 + b"v " * 32
        frames = [rows * 8] * 440
        with self.assertRaisesRegex(ValueError, "exceed RAM"):
            c.adaptive(frames, 64, 16, 10, range(440))

    def test_cost(self):
        model = Outer()
        model.push(b"aaa")
        model.push(b"aaa")
        self.assertEqual(model.finish(0), dict(raw=6, rle=3, huffman=257, lz256=6))
