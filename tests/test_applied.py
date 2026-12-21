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
