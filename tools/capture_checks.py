"""Small tests independent of archived audio and firmware."""

import unittest

import numpy as np

from .capture_recovery import combine, files
from .capture_signal import marks, peaks, regions


class CaptureChecks(unittest.TestCase):
    def setUp(self):
        self.data = bytes(range(256))
        bits = np.unpackbits(
            np.arange(256, dtype="u1")[:, None], axis=1, bitorder="little"
        )
        self.one = np.column_stack((bits, np.zeros(256), np.ones(256))).astype(bool)
        self.zero = ~self.one
        self.zero[:, 9] = True

    def test_drifting_opposite_passes(self):
        recovered = []
        rng = np.random.default_rng(42)
        for side, mask in enumerate((self.one, self.zero)):
            t = np.arange(2571)
            position = (200 + np.cumsum(93 + 2 * np.sin(t / 240))).astype(int)
            events = position[np.r_[True, np.zeros(10, bool), mask.ravel()]]
            x = rng.normal(0, 55, position[-1] + 300)
            for p in events:
                x[p - 22 : p] += 5000
            if side:
                x = x[::-1]
            groups = regions(peaks(x, 20, 1600, 61, 1 if side else -1), 50)
            self.assertEqual(len(groups), 1)
            m = marks(groups[0][::-1] if side else groups[0])
            recovered.append(np.stack([m, m]))
        self.assertEqual(combine(*recovered), self.data)
        with self.assertRaises(ValueError):
            combine(recovered[0], recovered[0])

    def test_dropout_and_conflict(self):
        a, b = np.stack([self.one] * 2), np.stack([self.zero] * 2)
        a[0, 1, 0] = False
        self.assertEqual(combine(a, b), self.data)
        a[1, 1, 0] = False
        with self.assertRaises(ValueError):
            combine(a, b)
        b[0, 4, 2] = True
        a[1, 1, 0] = True
        with self.assertRaises(ValueError):
            combine(a, b)
        b[0, 4, 2] = False
        a[:, 5, 9] = False
        with self.assertRaises(ValueError):
            combine(a, b)

    def test_noise_and_incomplete_files(self):
        noise = np.random.default_rng(1).normal(0, 60, 44100)
        self.assertFalse(regions(peaks(noise, 20, 1600, 61, -1), 50))
        start = b"\x01\x1f" + bytes(254)
        end = b"\x1c\x17" + bytes(254)
        self.assertEqual(list(files([end, start, end])), [(1, 3)])
        for bad in ([start], [start, start, end], [bytes(256)], [start, end[:-1]]):
            with self.assertRaises(ValueError):
                list(files(bad))
