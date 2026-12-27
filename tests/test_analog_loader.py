"""Small offline loader regressions. The time-intensive edge replays are opt-in."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import analog_loader as loader
from tools import analog_signal as signal
from tools.credits import listing


class Loader(unittest.TestCase):
    def test_fixed_clock(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(signal, "OUT", Path(tmp)),
        ):
            path = signal.pcm("input", [-5000, 0, 10, 5000], 321)
            self.assertEqual(
                path.read_text().split(),
                ["MV1", "321", "48000", "4", "-5000", "0", "10", "5000"],
            )
            path = signal.convert(Path(tmp) / "input.wav", 100, 0.01)
            self.assertEqual(path.read_text().split()[:4], ["MV1", "100", "48480", "4"])

    def test_framing(self):
        block = loader.frame(bytes(range(124)))
        self.assertEqual(block[:2], b"\x55\x7c")
        self.assertEqual(block[126], sum(range(124)) % 256)
        self.assertEqual(len(block), 128)
        levels = signal.encode_levels(block)
        for i, b in enumerate(block):
            middle = round((i + 0.5) * signal.HZ * signal.PERIOD / signal.TICKS)
            self.assertEqual(levels[middle], b * 10)

    def test_receiver_size(self):
        self.assertEqual(
            loader.bridge_listing(2),
            listing("software/analog-bridge.txt").splitlines(),
        )
        self.assertIn("#ВЫВОДА(,СА49,24)", loader.bridge_listing(24))
        for n in (1, 25):
            with self.assertRaises(ValueError):
                loader.bridge_listing(n)

    def test_modems(self):
        for mode in ("binary", "pam4", "fsk"):
            symbols, samples = signal.modulation(mode)
            samples = [
                samples[int((i + 0.5) * signal.HZ * signal.PERIOD / signal.TICKS)]
                for i in range(128)
            ]
            self.assertEqual(signal.recover(mode, samples), symbols)
