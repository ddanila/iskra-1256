"""Offline checks for the optional 1993 OCR import."""

import unittest

from tools import compatibility as suite
from tools.workbook import session, statements


class WorkbookTests(unittest.TestCase):
    def test_numbering_and_continuations(self):
        rows = statements('1 ПЕЧАТЬ?"А",\n214\nА00<2.3>,)\n2* ЦИКЛ+')
        self.assertEqual(rows, {1: 'ПЕЧАТЬ("А",А00(2.3),)', 2: "ЦИКЛ*"})
        for source in ("header", "1 A\n3 B", "1 A\n1 B"):
            with self.assertRaises(ValueError):
                statements(source)

    def test_unreviewed_input(self):
        for count in (1, 65):
            with self.assertRaises(ValueError):
                session("fit", "\n".join(f"{n + 1} A" for n in range(count)))

    def test_results(self):
        for key, body in (
            ("fit", "3.700 1.888 3.290000 1.683000\n-0.0025 0.5144"),
            ("error", "13.100 - ПPOMAX\n12.570 0.0355 3.18 0.056 0.45"),
        ):
            case = suite.Case("workbook-" + key, "")
            output = suite.RUN + "\n" + body + "\n:"
            self.assertEqual(suite.verify(case, output, []), "")
            self.assertTrue(suite.verify(case, body + "\n" + suite.RUN + "\n:", []))
            self.assertTrue(suite.verify(case, output.replace("0.0", "9.9"), []))
