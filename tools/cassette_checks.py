"""Waveform tests for the optional NumPy cassette workflow."""

import hashlib
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

from .cassette import codec, encode, pcm, recover


class Signals(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root / "recording.wav"

    def test_manual(self):
        # Fig. 3.21.1 shows separator 1 0 0 1 1 1 0 1 1.
        # 9D is the MSB-first *interpretation* of the first eight bits.
        self.assertEqual(
            codec("encode", b"\x9d", "msb", "even"),
            bytes([3, 1, 2, 2, 1, 1, 1, 2, 1, 1]),
        )

    def test_rates(self):
        data = bytes(range(256)) * 2
        for rate in (16000, 22050, 44100, 48000, 96000, 192000):
            with self.subTest(rate=rate):
                path = self.root / f"{rate}.wav"
                encode(
                    data, path, rate=rate, swap=True, skew=120, reverse=True, drift=0.05
                )
                decoded, r = recover(path, direction="reverse")
                self.assertEqual(decoded, data, r["errors"][:2])

    def test_empty(self):
        encode(b"", self.path)
        self.assertIsNone(recover(self.path)[0])
        self.assertEqual(
            recover(self.path, expected=hashlib.sha256(b"").hexdigest())[0], b""
        )

    def test_parity_and_direction(self):
        data = bytes(range(256))
        encode(
            data,
            self.path,
            analog=True,
            noise=0.025,
            drift=-0.04,
            skew=-100,
            order="lsb",
            parity="odd",
        )
        opts = {"order": "lsb", "parity": "odd"}
        self.assertIsNone(recover(self.path, **opts)[0])
        self.assertEqual(
            recover(self.path, expected=hashlib.sha256(data).hexdigest(), **opts)[0],
            data,
        )
        self.assertIsNone(recover(self.path, expected="0" * 64, **opts)[0])

    def test_pcm(self):
        for width in (1, 2, 3, 4):
            edge = 1 << (8 * width - 1)
            raw = b"".join(
                (x + (edge if width == 1 else 0)).to_bytes(
                    width, "little", signed=width > 1
                )
                for x in (-edge, 0, edge - 1)
            )
            self.assertEqual(pcm(raw, width, 1).ravel().tolist(), [-1, 0, 1 - 1 / edge])

    def test_damage(self):
        data = bytes(range(256))
        encode(data, self.path)
        with wave.open(str(self.path)) as f:
            raw = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").reshape(
                -1, 2
            )

        def trial(name, buf):
            target = self.root / (name + ".wav")
            with wave.open(str(target), "wb") as w:
                w.setparams((buf.shape[1], 2, 48000, 0, "NONE", ""))
                w.writeframes(buf.astype("<i2").tobytes())
            return recover(target, direction="forward")

        self.assertEqual(trial("offset", raw * [0.3, -0.6] + [2000, 500])[0], data)
        self.assertIsNone(trial("mono", raw[:, :1])[0])
        self.assertIsNone(trial("cut", raw[:-16000])[0])
        self.assertIsNone(trial("clip", np.maximum(raw * 2.0, -32768))[0])
        x = raw.copy()
        i = round(0.165 * 48000) + 2 * 24
        x[i : i + 10] = 0
        self.assertIsNone(trial("drop", x)[0])
        x[i : i + 10] = raw[i : i + 10, ::-1]
        bad, report = trial("corrupt", x)
        self.assertIsNone(bad)
        self.assertEqual(report["candidates"][0]["bad_bytes"], [0])


if __name__ == "__main__":
    unittest.main()
