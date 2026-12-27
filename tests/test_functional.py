"""End-to-end tests through keyboard contacts, checking device 5 only."""
import subprocess
import tempfile
import unittest

from tools.console import command, encode
from tools.credits import listing
from tools.functional import ROOT, image


class Functional(unittest.TestCase):
    def transcript(self, text=""):
        keys = b"".join(encode(line) for line in text.splitlines())
        result = subprocess.run(command(), input=keys, capture_output=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(b"keyboard wait", result.stderr)
        self.assertTrue(result.stdout.endswith(b":"))
        return result.stdout

    def test_cold_prompt_and_memory(self):
        self.assertEqual(self.transcript(), b":")
        self.assertIn(b"=2912", self.transcript("ЛИСТ"))

    def test_unreconstructed_setup_stops(self):
        _, valid = image()
        valid[0x216a] = 0
        with tempfile.NamedTemporaryFile() as mask:
            mask.write(valid)
            mask.flush()
            result = subprocess.run([*command()[:2], mask.name], input=b"",
                                    capture_output=True, timeout=10, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"fault=216a", result.stderr)
        self.assertFalse(result.stdout)

    def test_figure_5(self):
        self.assertIn(b"= 302.91608", self.transcript("36*8.25+35 SQR=>A00"))

    def test_reuse_and_recovery(self):
        screen = self.transcript("3+4=>A00\nA00*2=>A01\n1/0=>A02\n8-15=>A03")
        for value in (b"= 7.0000000", b"= 14.000000", b" 25\r\n", b"=-7.0000000"):
            self.assertIn(value, screen)

    def test_figure_28(self):
        program = listing(ROOT / "examples/figure28.txt")
        screen = self.transcript(program + "СЧЕТ\nЛИСТ")
        self.assertEqual(screen.count(b"10.000000 22.000000 8.1830695"), 2)
        self.assertIn(b"=2889", screen)

    def test_figures_31_and_32(self):
        screen = self.transcript(listing(ROOT / "examples/figure32.txt"))
        self.assertLess(screen.index(b"10.000000 22.000000 8.1830695"),
                        screen.index(b"0.0000000 22.000000 7.6912861"))

    def test_expression_after_print(self):
        screen = self.transcript("""#12.5=>A00
#PRINT(A00,)
#A00/5=>A01
#PRINT(A01,)
RUN""")
        self.assertLess(screen.index(b" 12.500000"), screen.index(b" 2.5000000"))
