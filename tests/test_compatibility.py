"""Regression sessions on the functional model, with no network dependency."""

import os
import subprocess
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch

from tools import compatibility as suite
from tools.console import command, display, encode
from tools.credits import listing
from tools.functional import image


class Compatibility(unittest.TestCase):
    def test_published_sessions(self):
        with TemporaryDirectory() as output, patch.object(suite, "OUT", Path(output)):
            for case in suite.cases():
                if not case.path or case.path.parent == suite.OUT:
                    continue
                with self.subTest(case=case.name):
                    item = suite.run(case)
                    if case.name == "manual-binary-output":
                        self.assertEqual(item["status"], "P7 GAP", item)
                        self.assertEqual(item["unresolved"], "22ff")
                        self.assertIn("pc=22ff", item["registers"])
                        self.assertEqual(item["source"], "СЧЕТ")
                        self.assertTrue(item["recent_contacts"])
                        self.assertTrue(
                            (suite.OUT / case.name / "tail.csv").stat().st_size
                        )
                    elif case.name in ("factory-03", "factory-06"):
                        self.assertEqual(item["status"], "PARTIAL", item)
                    else:
                        self.assertEqual(item["status"], "PASS", item)

    def test_curve_printers(self):
        with TemporaryDirectory() as output:
            for name in ("acid", "base", "redox", "complex"):
                with self.subTest(name=name):
                    path = suite.SW / f"workbook-{name}.txt"
                    program = path.read_text().removesuffix("1\n")
                    paper = Path(output) / name
                    with patch.dict(os.environ, ISKRA_PRINTER=str(paper)):
                        self.session(program + "2\n1\n1\n")
                    rows = display(paper.read_bytes()).splitlines()
                    self.assertEqual(suite.check_curve("workbook-" + name, rows), "")
                    self.assertTrue(any("!" in row and "*" in row for row in rows))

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
        proc = subprocess.run(command(), input=data, capture_output=True, timeout=10, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        text = display(proc.stdout)
        self.assertNotIn(suite.ERROR, text)
        return text.split(suite.RUN)[-1]

    def test_other_inputs(self):
        for num, inputs, expected in [
            (1, "91", "7.0000000"),
            (2, "1 1 0 2 0 3 0", "7.0000000 0.0000000"),
            (3, "1 0 0 0 1 0", "0.0000000 0.0000000 1.0000000"),
            # Orthogonal vectors, degree field is packed D.MMSS.
            (4, "1 0 0 0 1 0", "1.5707963 89.595999"),
            (5, "2 0 3 0", "7.9999997 0.0000000"),
            (6, "1 0 3ЗН 0 2 0", "2.0000000 0.0000000 1.0000000 0.0000000"),
            (7, "13", "4.0000000 1.0000000 0.0000000"),  # 16 - 2 - 1
            (8, "12 18", "36.000000"),
            (10, "3 2", "56.000000"),
            (11, "2 1", "1.0000000"),
            (12, "3 2", "2.0000000"),
            (13, "2 4 2 0 3ЗН 2", "2.0000000"),
            (14, "2 4 2 0 3ЗН 2", "2.0000000 2.0000000 0.0000000 -3.0000000"),
            (15, "2 4 1 2 2 0 3ЗН 2", "2.0000000 2.0000000"),
            (16, "2 4 2 0 3ЗН 2", "-3.0000000"),
            (17, "2 4 2 0 3ЗН 2", "-3.0000000 0.0000000 2.0000000 2.0000000"),
        ]:
            with self.subTest(num=num):
                program = (
                    listing(suite.SW / f"library-{num:02}.txt").split("СЧЕТ")[0]
                )
                result = self.session(program + "СЧЕТ\n" + "\n".join(inputs.split()))
                self.assertEqual(suite.numbers(result), expected.split())

    def test_generator_seed(self):
        program = listing(suite.SW / "library-09.txt").split("СЧЕТ")[0]
        values = suite.numbers(self.session(program + "СЧЕТ\n2 ~160"))
        self.assertEqual(len(values), 10)
        # Compare the first two iterations before decimal truncation accumulates.
        self.assertAlmostEqual(float(values[0]), 2 * 3125 / 2**26, delta=1e-9)
        self.assertAlmostEqual(float(values[1]), 2 * 3125**2 / 2**26, delta=1e-9)
        self.assertTrue(all(0 <= float(v) < 1 for v in values))

    def test_legendre_printed_variable(self):
        source = listing(suite.SW / "library-11.txt").rstrip()[:-1] + "0.5"
        self.assertEqual(suite.numbers(self.session(source))[1:], ["1.0000000"])
        self.assertEqual(
            suite.numbers(self.session(source.replace("Н=>А00", "Н=>И00", 1)))[1:],
            ["0.0898437"],
        )

    def test_keyboard_error_and_recovery(self):
        code = listing(suite.SW / "factory-keyboard.txt").split("@")[0]
        result = self.session(code + "@05\n7*8=>А00")
        self.assertRegex(result, r"HEПPABИЛЬHЫЙ KOД: +5")
        self.assertIn("56.000000", result)
        self.assertNotIn("TECT KЛAB ПPOШEЛ", result)

    def test_delimiters(self):
        program = listing(suite.SW / "manual-input.txt")
        for fields, expected in [
            ("2,,", "AB "),
            (",42,", "BC "),
            (",,42", "AB "),
            ("2,41,42", "AB "),
        ]:
            with self.subTest(fields=fields):
                self.assertIn(
                    expected, self.session(program.replace(",,,", fields + ","))
                )

    def test_storage_limit(self):
        for size in (35, 90):
            listing = ('#ПЕЧАТЬ("' + ("X" * size) + '",)\n') * (2912 // (size + 4) + 2)
            keys = b"".join(encode(s) for s in (listing + "СБРОС\nЛИСТ").splitlines())
            proc = subprocess.run(
                command(), input=keys, capture_output=True, timeout=10, check=True
            )
            text = display(proc.stdout)
            self.assertIn(suite.ERROR + "2\r", text)
            self.assertIn("=2912", text)

    def test_conversion_fields(self):
        for fmt in ("08", "18", "28", "38"):
            with self.subTest(fmt=fmt):
                result = self.session(
                    f"#СЕЛЕКТ(1,32,1)\n#0.000123ЗН=>А00\n#12.34=>А01\n"
                    f"#F03(А00,2,СА00,1,{fmt})\n#ПЕЧАТЬ(СА00,)\n"
                    f"#F02(СА00,1,А02,2,{fmt})\n#ПЕЧАТЬ(А02,А03,)\n"
                    "#А00-А02=>А04\n#ПЕЧАТЬ(А04,)\nСЧЕТ"
                )
                sep = "<1F>" if fmt[0] in "13" else ""
                fields = (
                    ("-1.2300000E-04", " 1.2340000E+01")
                    if fmt[0] in "23"
                    else ("-0.0001230", " 12.340000")
                )
                self.assertIn(sep.join(fields) + sep, result)
                self.assertIn("-0.0001230 12.340000", result)
                self.assertIn(" 0.0000000", result)

    def test_signed_binary_fields(self):
        for fmt, values in [
            (40, range(256)),
            (
                50,
                [
                    0,
                    1,
                    7,
                    9,
                    10,
                    99,
                    100,
                    999,
                    1000,
                    1234,
                    9999,
                    10000,
                    16384,
                    32767,
                    32769,
                    65535,
                ],
            ),
        ]:
            width = 1 if fmt == 40 else 2
            sign = 1 << (width * 8 - 1)
            for i in range(0, len(values), 4):
                block = values[i : i + 4]
                data = b"".join(v.to_bytes(width, "big") for v in block)
                result = self.session(
                    f"#HEX({data.hex()})=>СА00\n#F02(СА00,1,А00,4,{fmt})\n#ПЕЧАТЬ(А00,А01,А02,А03,)\nСЧЕТ"
                )
                self.assertEqual(
                    list(map(float, suite.numbers(result))),
                    [sign - v if v >= sign else v for v in block],
                )

    def test_conversion_ranges(self):
        for op in (
            "F03(А31,2,СА00,1,02)",
            "F02(СА00,1,А31,2,02)",
            "F03(А00,1,СА63,2,02)",
            "F02(СА63,2,А00,1,02)",
        ):
            proc = subprocess.run(
                command(),
                input=encode(op) + encode("7*8=>А00"),
                capture_output=True,
                check=True,
                timeout=10,
            )
            text = display(proc.stdout)
            self.assertIn(suite.ERROR + "23\r", text)
            self.assertIn("= 56.000000", text)

    def test_fractional_loops(self):
        for start, step, limit, values in [
            ("0", "0.2", "1.3", range(0, 14, 2)),
            ("1", "0.2ЗН", "0", range(10, -1, -2)),
            ("1", "0.2ЗН", "0.3ЗН", range(10, -4, -2)),
        ]:
            result = self.session(
                f"#{start}=>А00\n#ЦИКЛ(А00,{step},{limit})\n#ПЕЧАТЬ(А00,)\n#ЦИКЛ*\nСЧЕТ"
            )
            self.assertEqual(suite.numbers(result), [f"{i / 10:.7f}" for i in values])

    def test_square_rewrite(self):
        for power, expected in [
            ("2", "4.0000000"),
            ("2+1", "5.0000000"),
            ("21", "2097152.0"),
            ("2.5", "5.6568543"),
            ("2E+01", "1048576.0"),
        ]:
            result = self.session(f"#2^{power}=>А00\n#ПЕЧАТЬ(А00,)\nСЧЕТ")
            self.assertEqual(suite.numbers(result), [expected], power)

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
        self.assertEqual(mask[0x2140], 2)
        self.assertEqual(mask[0x22F1], 0)
