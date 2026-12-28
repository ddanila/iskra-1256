"""Small independent checks for offline applied studies."""

import unittest

from tools.applied import APPLIED, CONFIG, fit, link
from tools.instruments import Sweep, controllers, trials
from tools.metallurgy import euler


class Applications(unittest.TestCase):
    def test_ingot(self):
        base = [1, 1, 1, 10, 1, 0, 90, 100, 1, 0, 0, 0]
        self.assertEqual([round(x, 3) for _, x in euler(base)], [87.842, 90.152])
        for k, v in [(8, 0), (2, -1), (6, 0), (6, 100), (11, -1), (8, 0.00001)]:
            data = base.copy()
            data[k] = v
            with self.assertRaises(ValueError):
                euler(data)

    def test_sieve(self):
        mesh = [1, 2, 3, 4]
        self.assertGreater(fit(mesh, [1] * 4)[0], 0)
        for x, y in [
            (mesh, [25] * 4),
            (mesh, [1, 2, 0, 4]),
            (mesh, []),
            (mesh[::-1], [1] * 4),
        ]:
            with self.assertRaises(ValueError):
                fit(x, y)

    def test_controller(self):
        row = [(0, 255, 1)]
        for n in (1, 150):
            events = controllers(row * n, bytes([1, 0]) * n)
            self.assertEqual(events[-2][-1], 256)
            self.assertEqual(events[-1][0], n)
        for rows in ([], row * 151, [(256, 0, 1)], [(0, 1, 0)]):
            with self.assertRaises(ValueError):
                controllers(rows, b"")
        for options in ({"available": False}, {"delay": 4}):
            with self.assertRaises(TimeoutError):
                controllers(row, b"", **options)
        with self.assertRaises(EOFError):
            controllers(row, b"x")
        self.assertEqual(controllers(row, b"", cancel=0)[-1][2], "cancel")
        self.assertEqual(trials()["industrial"][2][2], "trigger")

    def test_sweep(self):
        s = Sweep()
        with self.assertRaises(ValueError):
            s.run()
        for a, b, c, d in [(2, 1, 1, 1), (0, 1, 0, 1), (0, 1, 1, -1)]:
            with self.assertRaises(ValueError):
                s.configure("Г3-110", "counter", a, b, c, d)
        s.configure("Г3-110", "counter", 1, 5, 2, 1)
        s.run(interrupt=1, cancel=True)
        self.assertEqual(s.state, "cancelled")
        self.assertEqual(s.readings, [4])

    def test_catalog(self):
        self.assertEqual(len(APPLIED), 10)
        for source in APPLIED.values():
            self.assertEqual(len(bytes.fromhex(source["sha256"])), 32)
            self.assertLessEqual(link(source).count("#"), 1)
        self.assertEqual(len(CONFIG["rubles"]), 7)
        self.assertTrue(all(len(r) == len(CONFIG["columns"]) for r in CONFIG["rows"]))


class Engineering(unittest.TestCase):
    def test_histograms(self):
        from tools.engineering import d50, passes

        self.assertEqual(d50([4, 2, 1], [50, 50]), 2)
        self.assertEqual(d50(list(range(15, -1, -1)), [5] * 14 + [30]), 5)
        self.assertEqual(
            passes([4, 2, 1], [50, 50], [25, 75], [100, 0]), [2, 1 + 2 / 3, 3]
        )
        for edges, shares in [
            ([1, 0], [100]),
            (list(range(16, -1, -1)), [5] * 15 + [25]),
            ([4, 4, 1], [50, 50]),
            ([4, 2, 1], [50, 40]),
            ([4, 2, 1], [101, -1]),
            ([4, 2], [50, 50]),
        ]:
            with self.assertRaises(ValueError):
                d50(edges, shares)
        with self.assertRaises(ValueError):
            passes([4, 2, 1], [2, 98], [10, 90], [20, 80])

    def test_equipment_and_fund(self):
        from tools.engineering import DATA

        self.assertEqual(set(map(int, DATA["dron"])), set(range(1, 14)))
        self.assertIn("1256", DATA["dron"]["12"])
        self.assertEqual([round(x[2] * 10) for x in DATA["fund"]], list(range(14, 23)))
        self.assertEqual(
            min(DATA["fund"], key=lambda x: x[4]), [1.32, 1.32, 1.8, 259, 82]
        )


class International(unittest.TestCase):
    def test_scans(self):
        from tools.international import acquire, align, exhibits, calibration

        lab = exhibits()
        self.assertEqual(lab["lag"], 1)
        self.assertEqual(lab["average"][0], 105)
        self.assertEqual(lab["scanner"][-1], (1200, 32, 100))
        self.assertEqual(acquire([-500, 500], 0, 1)[1], (150, 4, 500))
        self.assertAlmostEqual(calibration(0.06), 1.131664)
        for args in [([], 0), ([501], 0), ([1], 0, 2), ([0], 0, 1, 149)]:
            with self.assertRaises(ValueError):
                acquire(*args)
        with self.assertRaises(ValueError):
            align([1] * 6, [1] * 6)

    def test_equations(self):
        import math
        from tools.international import GERMANIUM, band_gap, pattern, rate

        self.assertAlmostEqual(band_gap(GERMANIUM), 0.7990006, places=5)
        self.assertAlmostEqual(rate([12, 6, 3, 1.5], 5), math.log(2) / 5)
        for data in [[(20, 0), (30, 1)], [(20, 1), (-274, 2)], [(1, 1), (1, 3)]]:
            with self.assertRaises(ValueError):
                band_gap(data)
        for args in [([1, 1, 1], 1), ([4, 3, 1], 0), ([2, 1], 1)]:
            with self.assertRaises(ValueError):
                rate(*args)
        a, b = pattern([(1, 0), (1, 0)])
        self.assertEqual(a, 2)
        self.assertAlmostEqual(b, 0)

    def test_events(self):
        from tools.international import recorder, antenna_samples

        self.assertEqual(recorder(1, [[1, 0, 1], [0, 1, 0]]), [1, 0])
        with self.assertRaises(TimeoutError):
            recorder(1, [[1, 0], [0, 1]])
        with self.assertRaises(ValueError):
            recorder(0, [[1], [1, 0]])
        with self.assertRaises(ValueError):
            antenna_samples([0, 99], [(1, 2), (3, 4)])
        self.assertEqual(antenna_samples([3], [(3, 4)])[0][:3], (1, 3, 5))

    def test_international_sources(self):
        from tools.international import SOURCES
        from tools.literature_run import SOURCES as original

        self.assertFalse(set(SOURCES) & (set(APPLIED) | set(original)))
        for row in SOURCES.values():
            self.assertTrue(link(row).startswith("https://"))
            self.assertLessEqual(link(row).count("#"), 1)
            if "sha256" in row:
                self.assertEqual(len(bytes.fromhex(row["sha256"])), 32)
            self.assertIn("documented", dict(row["claims"]))

    def test_cloud_pass(self):
        from tools.international import TEMPERATURE, LIQUID, thermals

        # Exact ±0.1 °C differences do not start a region.
        self.assertEqual(thermals([190, 210], [1, 1]), [])
        self.assertEqual(
            thermals(TEMPERATURE, LIQUID), [(1, 2, 2, 30, 7), (5, 6, 5, -25, 6)]
        )
        self.assertEqual(
            thermals([200, 180, 200, 220], [1, 2, 3, 4])[-1], (3, 3, 3, 20, 4)
        )
        with self.assertRaises(ValueError):
            thermals([200], [])

    def test_partial_archive(self):
        import hashlib
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from tools import international, archive

        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            sources = {
                k: dict(
                    file=k + ".pdf",
                    url="original",
                    sha256=hashlib.sha256(b"ok").hexdigest(),
                )
                for k in ("crimea", "smirnov")
            }

            def fetch(name, url, digest, strict):
                self.assertTrue(strict)
                if name == "literature/crimea":
                    raise SystemExit("unavailable")
                self.assertEqual(url, international.MIRRORS["smirnov"])
                (out / "smirnov.pdf").write_bytes(b"ok")

            with (
                patch.object(international, "OUT", out),
                patch.object(international, "SOURCES", sources),
                patch.object(archive, "download", fetch),
            ):
                with self.assertRaisesRegex(SystemExit, "unavailable"):
                    international.archive(True)
                self.assertTrue((out / "smirnov.pdf").exists())
                (out / "crimea.pdf").write_bytes(b"changed")
                with self.assertRaisesRegex(SystemExit, "wrong SHA-256"):
                    international.archive(True)
                self.assertEqual((out / "crimea.pdf").read_bytes(), b"changed")

    def test_terminal_diagnostics(self):
        from tools.applied import result_columns

        for code in ("25", "28", "43"):
            row = dict(id="probe", diagnostic=code, screen=f"OШИБKA {code}\r\n:")
            self.assertEqual(result_columns(row), (code, code))
            with self.assertRaises(ValueError):
                result_columns(dict(row, screen="OШИБKA 1\r\n:"))
        trainer = dict(
            id="trainer", diagnostic="!0115 ERROR", screen="!0115 ERROR  \r\n"
        )
        self.assertEqual(result_columns(trainer), ("!0115 ERROR", "!0115 ERROR"))
