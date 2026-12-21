"""Offline controls for the historical source comparisons."""

import binascii
import unittest
from decimal import Decimal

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
            background,
            concentration,
            intensity,
            interpolate,
            scan,
            synthetic,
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

    def test_operator_sequence(self):
        from tools.nord4 import acquisition, synthetic

        D = Decimal
        refs = [
            (D("4.26"), D("28.72"), 1, 4, D("6.5")),
            (D("2.55"), 1, 1, 4, D("12.5")),
        ]
        steps = [
            (5, 7, synthetic([(30, 12)])),
            (8, 10, None),
            (11, 13, synthetic([(30, 20)])),
        ]
        log, result = acquisition(refs, steps, 1, [(11, 13, synthetic([(30, 24)]))])
        self.assertEqual([x[-1] for x in log], ["scan", "skip", "scan", "repeat"])
        self.assertEqual(result[0], D("28.72") * 144 / 264)
        for array, schedule in [
            (refs[::-1], steps),
            (refs, steps[:1]),
            (refs, [(5, 6, [10] * 40)]),
            (refs, [(5, 7, [10] * 55)]),
            (refs * 13, steps),
        ]:
            with self.assertRaises(ValueError):
                acquisition(array, schedule, 1)

    def test_link_conditions(self):
        from tools.rostov import Link

        link = Link()
        self.assertEqual(link.transfer("ВВОД П", b"123", 3, delay=2), b"123")
        for i, value in enumerate(b"123"):
            self.assertEqual(
                link.events[4 * i : 4 * i + 4],
                [
                    ("read", "0o164374", "busy"),
                    ("read", "0o164374", "busy"),
                    ("read", "0o164374", "ready"),
                    ("write", "0o164376", value),
                ],
            )
        self.assertEqual(
            [link.slot(a) for a in range(0o164000, 0o164400, 2)], list(range(128))
        )
        for address in [0o163776, 0o164375, 0o164400]:
            with self.assertRaises(ValueError):
                link.slot(address)
        with self.assertRaises(EOFError):
            link.transfer("ВВОД М", b"x", 2)
        with self.assertRaises(TimeoutError):
            link.transfer("ВВОД М", b"xy", 2, connected=False)


class DeepChecks(unittest.TestCase):
    def test_shared_standard(self):
        from tools.nord4_analysis import table

        result = table()
        self.assertGreater(result["lowerExclusive"], result["upperInclusive"])
        self.assertEqual(sum(r["truncated"] for r in result["rows"]), 7)
        self.assertFalse(any(r["grossNearest"] for r in result["rows"]))

    def test_registers(self):
        from tools.rostov import Link

        link = Link()
        with self.assertRaises(BlockingIOError):
            link.access(link.DATA)
        with self.assertRaises(LookupError):
            link.access(0o164372, 1)
        with self.assertRaises(ValueError):
            link.access(link.STATUS, 1)
        link.status = "ready"
        with self.assertRaises(ValueError):
            link.access(link.DATA, 256)
        self.assertIsNone(link.data)
        link.access(link.DATA, 255)
        self.assertEqual(link.access(link.STATUS), "busy")
        self.assertEqual(link.data, 255)

    def test_partial_link(self):
        from tools.rostov import Link

        link = Link()
        with self.assertRaises(TimeoutError):
            link.transfer("ВЫВОД М", b"abc", 3, disconnect_at=1)
        self.assertEqual(
            [v for op, addr, v in link.events if addr == oct(link.DATA)], [97]
        )
        self.assertEqual(link.transfer("ВЫВОД М", b"bc", 2), b"bc")


class Sources(unittest.TestCase):
    def test_inventory(self):
        from tools.literature_run import SOURCES

        self.assertEqual(
            set(SOURCES), {"sverdlov", "nord4", "rostov", "lpi86", "lpi87"}
        )
        for row in SOURCES.values():
            self.assertRegex(row["sha256"], r"^[0-9a-f]{64}$")
            self.assertTrue(row["url"].startswith("https://"))
            self.assertTrue(1 <= row["pages"][0] <= row["pages"][1])
            self.assertTrue(row["claims"])
            for state, claim in row["claims"]:
                self.assertIn(
                    state,
                    {
                        "observed",
                        "documented",
                        "reconstructed",
                        "contradicted",
                        "unresolved",
                    },
                )
                self.assertTrue(claim.strip())

    def test_reject_changed_edition(self):
        import hashlib
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        from tools import archive

        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(archive, "OUT", Path(folder)),
        ):
            path = Path(folder) / "test.pdf"
            path.write_bytes(b"%PDF-wrong")
            original = hashlib.sha256(b"%PDF-original").hexdigest()
            with self.assertRaises(SystemExit):
                archive.download("test", "unused", original, strict=True)
            self.assertEqual(path.read_bytes(), b"%PDF-wrong")
