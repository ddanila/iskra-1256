"""Regression sessions on the stock 4 KiB model, with no network dependency."""

import subprocess
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch

from tools import compatibility as suite
from tools.console import command, display, encode
from tools.functional import image


class Compatibility(unittest.TestCase):
    def test_published_sessions(self):
        with TemporaryDirectory() as output, patch.object(suite, "OUT", Path(output)):
            for case in suite.cases():
                if not case.path or case.path.parent == suite.OUT:
                    continue
                with self.subTest(case=case.name):
                    item = suite.run(case)
                    if case.name == "factory-keyboard":
                        self.assertEqual(item["status"], "P7 GAP")
                        self.assertIn("fault=2140", item["detail"])
                        self.assertTrue(
                            (suite.OUT / case.name / "tail.csv").stat().st_size
                        )
                    elif case.name in ("factory-03", "factory-06"):
                        self.assertEqual(item["status"], "PARTIAL", item)
                    else:
                        self.assertEqual(item["status"], "PASS", item)

    def test_echo_cannot_pass(self):
        case = suite.Case("factory-01", "")
        self.assertTrue(suite.verify(case, ':1 "TECT 1 ПPOШEЛ"\n:CЧET \n:', []))
        case = suite.Case("library-01", "", expected="127.00000")
        self.assertTrue(suite.verify(case, ":CЧET \n?127.00000\n:", []))

    def test_contacts(self):
        self.assertEqual(encode("= =>"), b"9b 21 51 ")
        self.assertEqual(encode('"A A"'), b"92 3a 20 3a 92 51 ")
        self.assertEqual(encode("СЧЕТ ~35"), b"4c 51+35 ")
        self.assertEqual(encode("@56 4f"), b"56 4f ")
        with self.assertRaises(ValueError):
            encode("СЧЕТ ~0")

    def session(self, source):
        data = b"".join(encode(s) for s in source.splitlines())
        proc = subprocess.run(command(), input=data, capture_output=True, timeout=10)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        text = display(proc.stdout)
        self.assertNotIn(suite.ERROR, text)
        return text.split(suite.RUN)[-1]

    def test_other_inputs(self):
        for num, inputs, expected in [
            (1, "91", "7.0000000"),
            (3, "1 0 0 0 1 0", "0.0000000 0.0000000 1.0000000"),
            (17, "2 4 2 0 3ЗН 2", "-3.0000000 0.0000000 2.0000000 2.0000000"),
        ]:
            with self.subTest(num=num):
                program = (
                    (suite.SW / f"library-{num:02}.txt").read_text().split("СЧЕТ")[0]
                )
                result = self.session(program + "СЧЕТ\n" + "\n".join(inputs.split()))
                self.assertEqual(suite.numbers(result), expected.split())

    def test_powers(self):
        text = self.session("1.2345678^2=>A00\n1.2345678*1.2345678=>A01\n2^2=>A02")
        self.assertEqual(text.count("= 1.5241577"), 2)
        self.assertIn("= 4.0000000", text)
        self.assertIn(" 4.0000000", self.session("#2^2=>A02\n#PRINT(A02,)\nRUN"))

    def test_descending_across_zero(self):
        result = self.session(
            "#3=>А00\n#ЦИКЛ(А00,1ЗН,2ЗН)\n#ПЕЧАТЬ(А00,)\n#ЦИКЛ*\nСЧЕТ"
        )
        self.assertEqual(suite.numbers(result), [f"{i:.7f}" for i in range(3, -3, -1)])

    def test_image_guard(self):
        _, mask = image()
        self.assertEqual(mask.count(1), 15872)
        self.assertEqual(mask[0x23F9], 2)
        self.assertEqual(mask[0x2140], 0)
