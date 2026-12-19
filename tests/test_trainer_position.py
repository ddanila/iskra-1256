import unittest

from tools.reading_stops import last_write
from tools.trainer_position import case_for, check_guard, layout, recurring, selection


class TrainerPosition(unittest.TestCase):
    def test_positions(self):
        for double, width, base in ((False, 4, 0x119), (True, 7, 0x11F)):
            goals = set()
            for code in range(256):
                n, spaces, pointer = layout(code, double)
                self.assertEqual(pointer, base + width * n + spaces)
                self.assertEqual(pointer & 255, code)
                self.assertIn(spaces, range(width))
                self.assertIn(
                    "3STOP" + " " * spaces + "\n", case_for(code, double).source
                )
                goals.add(pointer)
            self.assertEqual(goals, set(range(base + 256, base + 512)))
        for code in (-1, 256):
            with self.assertRaises(ValueError):
                layout(code, False)

    def test_guard_does_not_count_target(self):
        picked = selection(0xC3, 10)
        self.assertEqual(
            (picked.slot, picked.target, picked.step), (0x3811, 0x3825, 22)
        )
        rows = [b"R 22 3816 30 -> 3825".split(), b"S 22 3825 34 unlisted".split()]
        check_guard(0xC3, picked, rows)
        for end in (b"S 23 3825 34 unlisted", b"S 22 3825 2a unlisted", b"S 22 budget"):
            with self.assertRaises(ValueError):
                check_guard(0xC3, picked, [rows[0], end.split()])
        with self.assertRaises(ValueError):
            check_guard(
                0xC3, picked, [rows[0], b"R 23 3825 34 -> 3826".split(), rows[1]]
            )

    def test_second_use(self):
        self.assertEqual(selection(0xC2, 1).reader, 0x2919)
        self.assertEqual(selection(0xC8, 1).slot, 0x3816)
        self.assertEqual(selection(0xDF, 1).target, 0x394E)
        self.assertEqual(selection(0xDF, 1).byte, 0)

    def test_cycle_compares_accesses(self):
        records = []
        for i in range(3):
            records.extend(
                [
                    [b"r", str(i).encode(), b"0047", b"0f", b"ff"],
                    [b"R", str(i).encode(), b"3502", b"24", b"->", b"3504"],
                ]
            )
        self.assertTrue(recurring(records, 0, 1))
        self.assertFalse(recurring(records[:-1], 0, 1))
        records[2][-1] = b"0f"
        self.assertFalse(recurring(records, 0, 1))

    def test_last_write_counts_same_value_stores(self):
        write = [0, 1, 0, 0, 0, 0, 0, 1, 0x7B, 255, 5, 5]
        read = [1, 2, 0, 0, 0, 0, 0, 0, 0x7B, 255, 5, 5]
        rows = [write, read, write, read]
        self.assertEqual(last_write(rows, 0x7B, 2), 0)
        self.assertEqual(last_write(rows, 0x7B, 4), 2)
        with self.assertRaises(ValueError):
            last_write(rows, 0x7C, 4)
