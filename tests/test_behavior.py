"""Small regressions using the same keyboard streams as the hardware sheet."""

import unittest
from pathlib import Path
from tools import behavior
from tools.selector_report import index


class Behavior(unittest.TestCase):
    def test_checklist(self):
        sheet = Path("docs/hardware-tests-ru.md").read_text()
        for spec in behavior.cases(True):
            row = behavior.trainer_row(spec)
            self.assertIn(row["expected"][2:], sheet)
        self.assertIn(behavior.boolean(3, 1, 0)[0].source, sheet)

    def test_recovery(self):
        self.assertIn("OШИБKA 7", behavior.countdown("И00", True)["output"])
        self.assertNotIn("OШИБKA 7", behavior.countdown("А00")["output"])

    def test_page_boundary(self):
        rom = bytearray(16384)
        rom[0x1FF] = 0x30
        rom[0x2FE] = 0x26
        entries = [(0x1FF, 0, "0x3", 1), (0x2FE, 8192, "0x1", 4)]
        self.assertEqual(
            index(rom, entries),
            {
                0x101: [[0x1FF, 0, 1, 0]],
                0x102: [[0x1FF, 0, 1, 1]],
                0x200: [[0x2FE, 8192, 4, 0]],
            },
        )
