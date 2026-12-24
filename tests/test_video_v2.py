import unittest
from tools import video_codec as v1, video_v2 as v2
from tools.native_video import lower, delay


class Video(unittest.TestCase):
    def test_roundtrip(self):
        for w, h in ((32, 8), (48, 10), (64, 16)):
            blank = b" " * (w * h)
            frames = [
                blank,
                blank,
                blank[:-1] + b"+",
                bytes(range(32, 128)) * (w * h // 96) + blank[: w * h % 96],
                blank,
            ] * 5
            for codec in (v1, v2):
                stream = codec.encode(frames, w, h, 3)
                self.assertEqual(lower(stream)[0], frames)
                for bad in (
                    stream[:8],
                    stream[:-1],
                    stream + b"!",
                    stream[:-1] + bytes([stream[-1] ^ 1]),
                ):
                    with self.assertRaises(ValueError):
                        list(v2.records(bad))

    def test_modes(self):
        old = b" " * 1024
        new = old[:-1] + b"v"
        self.assertEqual(v2.edits(old, new), b"E\xff\x0f")
        for body in (v2.rows(old, new, 64), v2.edits(old, new)):
            self.assertEqual(v2.decode(old, body, 64, 16), new)
        for body in (
            b"E\x00",
            b"E\x00\x10",
            b"E\0\0\0\0",
            b"B\x01\x40",
            b"B\x82",
            b"B" + bytes(17),
        ):
            with self.assertRaises(ValueError):
                v2.decode(old, body, 64, 16)
        for body in (b"B" + bytes(16), b"E"):
            with self.assertRaises(ValueError):
                v2.decode(None, body, 64, 16)

    def test_delay(self):
        for t in range(0, 2000000, 79):
            (hi, lo), ticks = delay(t)
            self.assertEqual(ticks, (hi * 256 + (lo or 256) - 1) * 116 + hi * 144)
            self.assertLessEqual(abs(ticks - t), 260)
