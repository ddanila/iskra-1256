"""Trainer verification oracles, including diagnostics and physical ROM roles."""

import unittest

from tools.trainer import contacts, program
from tools.trainer_cases import Case, candidates, cases
from tools.trainer_coverage import check, next_byte, roles, summarize


class TrainerEvidence(unittest.TestCase):
    def test_program_units_and_keyboard(self):
        self.assertEqual(program("END\n"), "END$$")
        self.assertEqual(program("END$\nEND$\n"), "END$\nEND$")
        self.assertEqual(list(contacts("PROCEDURE ARRAY")), [0xDB, 15, 0xDF])
        self.assertNotIn(0xDB, list(contacts("'PROCEDURE'")))
        self.assertEqual(list(contacts("<EDIT><LINE><DELETE>")), [36, 79, 80])

    def test_numbers_come_from_results(self):
        case = Case("one", "f", "", (2,))
        check(case, "A=17\n!0003 RUN\n A=1 \n 0.200000E+01\n!0017 STOP")
        for bad in [
            "2\n!0003 RUN\n!0017 STOP",
            "!0003 RUN\n2",
            "!0003 RUN\n2\n!0115 ERROR\n!0017 STOP",
            "!0003 RUN\n2\n3\n!0017 STOP",
        ]:
            with self.assertRaises(ValueError):
                check(case, bad)

    def test_first_error(self):
        case = Case("bad", "a", "", error="0050")
        check(case, "!0050 ERROR  X\n!0025 ERROR")
        with self.assertRaises(ValueError):
            check(case, "!0025 ERROR\n!0050 ERROR")

    def test_coverage_counts_distinct_roles(self):
        rom = bytearray(16384)
        rom[0x1FF] = 0x2E
        rom[3] = 0x30
        events = {
            ("P", 0x1FF),
            ("E", 0x1FF, 0x101),
            ("E", 0x1FF, 0x140),
            ("T", 3, 0x100, 251),
        }
        self.assertEqual(next_byte(0x1FF, 1), 0x100)
        self.assertEqual(roles(events, rom)[0x100], 6)
        result = summarize(events, rom)
        self.assertEqual(
            (result["pc"], result["unknown"], result["both"], result["selectors"]),
            (1, 16382, 1, 1),
        )

    def test_stable_generation(self):
        self.assertEqual(list(candidates(7, 12)), list(candidates(7, 12)))
        names = [c.name for c in cases()]
        self.assertEqual(len(names), len(set(names)))
