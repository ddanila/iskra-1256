"""Small codec and tape controls without external video, ROM or NumPy."""

from pathlib import Path
import random
import unittest

from tools import video_journey as journey
from tools.video import schedule
from tools.video_codec import WHITE, decode_frame, encode, options, records, runs
from tools.video_import import compile_clip
from tools.video_scene import listing, scene


class Video(unittest.TestCase):
    def test_round_trip(self):
        rng = random.Random(1256)
        for w, h in ((1, 1), (32, 8), (60, 12), (64, 16)):
            blank = b" " * (w * h)
            lit = bytes([WHITE]) * len(blank)
            pattern = (lit[:1] + b" ") * ((len(blank) + 1) // 2)
            frames = [blank] * 18 + [lit, pattern[: len(blank)], blank, lit]
            frames.extend(
                bytes(rng.choices(palette, k=len(blank)))
                for palette in (b" v", b" .+v", bytes(range(32, 128)))
            )
            actual = [
                f
                for count, _, f in records(encode(frames, w, h, 4))
                for _ in range(count)
            ]
            self.assertEqual(frames, actual)

    def test_commands(self):
        frames = list(scene())
        self.assertEqual(listing(), Path("software/video.txt").read_text())
        self.assertEqual(len(frames), 36)
        for a, b in zip(frames, frames[1:]):
            for body in options(a, b, 48):
                self.assertEqual(decode_frame(a, body, 48, 10), b)
        a = b" v v"
        for code, b in enumerate((a, b"vvvv", b"    ", b"v v ")):
            self.assertEqual(decode_frame(a, b"R" + bytes([64 * code + 3]), 4, 1), b)
        self.assertEqual(runs(a, b"v v "), b"R\xc3")

    def test_damage(self):
        s = encode([b" v", b"vv"], 2, 1, 5)
        for bad in (b"", s[:-1], s + b"!", s[:9], s[:-1] + bytes([s[-1] ^ 1])):
            with self.assertRaises(ValueError):
                list(records(bad))
        for body in (
            b"R",
            b"R\xff",
            b"D\x01",
            b"D\x01\x00",
            b"K\x01",
            b"S\0\0\3vvv",
            b"Z",
            b"L\x01v",
        ):
            with self.assertRaises(ValueError):
                decode_frame(b"vv", body, 2, 1)
        with self.assertRaises(ValueError):
            decode_frame(None, b"D", 2, 1)

    def test_stock_compilation_and_sparse_rows(self):
        text, writes = compile_clip(encode([b"vv  ", b"vv v"], 2, 2, 5))
        self.assertTrue(text.endswith("СЧЕТ\n"))
        self.assertEqual(writes[-1], b"\x01\n v")
        with self.assertRaises(ValueError):
            compile_clip(encode([b" v", b"vv"] * 100, 2, 1, 1))

    def test_journey(self):
        frames = list(journey.frames())
        self.assertEqual(len(frames), 288)
        for start in range(0, 288, 96):
            segment = frames[start : start + 96]
            self.assertEqual(segment[1:48], segment[:48:-1])
            self.assertEqual(len(set(segment)), 49)
        stream = b"\x0e\x03" + b"".join(frames) + b"\x01"
        self.assertEqual(journey.verify_stream(stream), (2, 78050))
        for bad in (
            stream[:-1],
            stream[:300] + stream[301:],
            stream.replace(b"v", b" ", 1),
        ):
            with self.assertRaises(ValueError):
                journey.verify_stream(bad)

    def test_zone_boundaries(self):
        self.assertEqual(schedule([256, 1], 128, 1, 5)["firstStall"], 1)
        self.assertIsNone(schedule([256, 1], 128, 2, 5)["firstStall"])
        self.assertEqual(schedule([512, 1], 128, 2, 5)["firstStall"], 1)
        self.assertIsNone(schedule([128] * 8, 1024, 2, 5)["firstStall"])
