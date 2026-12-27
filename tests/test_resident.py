"""Cold-boot tests of the resident editor and translator."""

import unittest
from tools.interactive.console_rom import RAM, build
from tools.interactive.session import session
from tools.interactive.release import EDIT, replay, verify


class Resident(unittest.TestCase):
    def screen(self, text):
        result, _, stats, _ = session(text)
        self.assertLessEqual(stats["depth"], 16)
        return result.splitlines()

    def test_editor(self):
        self.assertEqual(self.screen(EDIT)[-2:], ["210", "465"])
        self.assertEqual(
            self.screen("20PRINTX\n10X=7\n<RUN>10\n<RUN>10X=6\n10X=9STOP<RUN>"),
            ["7", "0", "6"],
        )
        self.assertEqual(self.screen("10X=7\n20Y=8\n<LINE>10\n"), ["10 X=7"])
        self.assertEqual(
            self.screen("1X=5\n2PRINTX\n<RUN>=X+1\n=65536\n=65535\n"),
            ["5", "6", "?3 0", "65535"],
        )

    def test_controls(self):
        code = "1X=1\n2X=X+2\n3PRINTX\n"
        self.assertEqual(
            self.screen(code + "<BREAK>2\n<RUN>=X\nSTEP=X\nCONTINUE"),
            ["!2", "1", "!3", "3", "3"],
        )
        self.assertEqual(self.screen(code + "<RUN>STOPCONTINUE"), ["!1", "3"])
        self.assertEqual(
            self.screen(code + "STEP2X=4\nCONTINUE<RUN>"), ["!2", "?9 0", "4"]
        )
        self.assertEqual(
            self.screen("1PROCZ\n2X=X+1\n3END\n4CALLZ\n5PRINTX\n<RUN><RUN>"), ["1", "1"]
        )

    def test_arithmetic(self):
        self.assertEqual(
            self.screen(
                "=2+3*4\n=65535+1\n=9 MOD 4\n=3 SHL 2\n=65535 SLT 1\n=4096 QMUL 2048\n=8192 NORM 1\n"
            ),
            ["14", "0", "1", "12", "1", "2048", "1"],
        )
        self.assertEqual(self.screen("1BYTE X\n2X=255+2\n3PRINTX\n<RUN>"), ["1"])
        self.assertEqual(
            self.screen(
                "1FORI=1UNTIL2\n2FORJ=1UNTIL3\n3X=X+I*J\n4END\n5END\n6PRINTX\n<RUN>"
            ),
            ["18"],
        )

    def test_errors(self):
        for code, expected in [
            ("X=3/0", "?11 1"),
            ("Y=A[256]", "?7 1"),
            ("ELSE", "?5 1"),
            ("IF1", "?5 1"),
            ("CALLZ", "?10 1"),
            ("PROCZ\n2CALLZ\n3END\n4CALLZ", "?10 2"),
            ("X=((((((1))))))", "?8 1"),
        ]:
            with self.subTest(code=code):
                self.assertEqual(self.screen("1" + code + "\n<RUN>"), [expected])
        self.assertEqual(self.screen("1X=\n<RUN>1X=4\n2PRINTX\n<RUN>"), ["?1 1", "4"])

    def test_pages(self):
        lines = "".join(f"{i}X=X+3\n" for i in range(1, 97))
        out, ram, _, _ = session(lines + "97PRINTX\n<RUN>1X=10\n<RUN>")
        self.assertEqual(out.splitlines(), ["288", "295"])
        self.assertEqual(ram[RAM["work"]], 5)
        self.assertTrue(
            self.screen(
                lines + "".join(f"{i}X=X+1\n" for i in range(97, 121)) + "<RUN>"
            )[-1].startswith("?6 ")
        )
        self.assertIn(
            "?4 ",
            self.screen("".join(f"{i}X=" + "1" * 55 + "\n" for i in range(1, 20)))[-1],
        )

    def test_circuit(self):
        self.assertGreater(replay(), 10000)
        self.assertEqual(len(build()[1][0]), 16384)

    def test_native(self):
        for name in ("sum", "decimal", "game", "sort"):
            with self.subTest(program=name):
                verify(name)
