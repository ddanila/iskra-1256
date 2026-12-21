"""Offline controls for the historical source comparisons."""

import binascii
from decimal import Decimal
import unittest

from tools.basic_identify import decode, listing, unpack


def record(b):
    b = b.ljust(256, b"\x00")
    return b + (binascii.crc_hqx(b, 65535) ^ 65535).to_bytes(2, "big") + b"\xff" * 3


class Cassette(unittest.TestCase):
    def test_links(self):
        h = record(bytes.fromhex("a5 7465737420202020 80 0c00 6000 1e08"))
        body = bytes.fromhex("2708 6400 a0 20 0f28 00 0000 01")
        result = decode(h, record(body))
        self.assertEqual(result["lines"][0]["text"], "WIDTH 40")
        self.assertEqual(result["remainder"], "000001")
        self.assertTrue(decode(h, body[:6])["partial"])
        for bad in (b"\x20" + body[1:], body[:-3] + b"123"):
            with self.assertRaises(ValueError):
                decode(h, record(bad))
        with self.assertRaises(ValueError):
            unpack(h[:3] + b"!" + h[4:])

    def test_context(self):
        self.assertEqual(
            "".join(listing(b'\xc9 \xdd:\x91"\xc9":\x8f\xd9\xb0')),
            'KEY OFF:PRINT"Щ":REM\'А',
        )
        with self.assertRaises(ValueError):
            list(listing(b"\x1c\x00"))


class Spectrum(unittest.TestCase):
    def test_synthetic(self):
        from tools.nord4 import (
            scan,
            synthetic,
            background,
            intensity,
            interpolate,
            concentration,
        )

        flat = synthetic([])
        self.assertEqual(list(scan(flat)), [])
        self.assertEqual(list(scan(synthetic([(0, 8)]))), [])
        self.assertEqual(
            [x["index"] for x in scan(synthetic([(28, 12), (33, 10)]))], [28, 33]
        )
        (strong,) = scan(synthetic([(30, 12)]))
        self.assertEqual(
            (strong["left"], strong["right"], strong["printed"], strong["exceeds"]),
            (26, 34, False, True),
        )
        self.assertEqual(strong["integral"], 992)
        self.assertEqual(len(background(flat)), 3)
        self.assertEqual(len(background(list(range(100, 160)))), 2)
        self.assertEqual(interpolate((5, 100), (7, 110), 6), 105)
        self.assertEqual(intensity([2, 4, 3], 1, 2), 7)
        self.assertEqual(concentration(10, 1092, 100, 9, 1200, 100, 9), Decimal("6.4"))
        with self.assertRaises(ZeroDivisionError):
            concentration(10, 1092, 100, 9, 900, 100, 9)
        for args in ([], flat[:40], flat[:-1], [-1] * 60):
            with self.assertRaises(ValueError):
                background(args)
        with self.assertRaises(ValueError):
            intensity([1], 1, 2)
