"""Small tests of the trusted renderer and evidence handling. No solver required."""
import json
from pathlib import Path
import tempfile
import unittest

from tools.equivalence import c_input, replace_once, rtl_input
from tools.equivalence_reference import SELECTORS, render


class Equivalence(unittest.TestCase):
    def setUp(self):
        self.text = "".join(
            f"Emit {op} {sel} Page (Byte (Plus Offset (Num 2))) Acc Z C Arg Z C Z ∷ "
            for op, sel in SELECTORS.items()
        ) + "[]"

    def test_widths(self):
        self.assertIn("offset + 2u", render(self.text, False))
        self.assertIn("16'd0 | offset", render(self.text, True))
        for bad in ["(Num 256)", "(Plus Acc Arg)", "(Choose Acc Acc Arg)",
                    "(Bad Arg)", "(Byte (Plus (Num 65535) Arg))"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                render(self.text.replace(" Acc ", f" {bad} ", 1), True)

    def test_protocol(self):
        for bad in [self.text + " []", self.text.replace("32 9", "32 11"),
                    self.text.replace("45 0", "44 0"), self.text.replace("Page", "Arg")]:
            with self.assertRaises(ValueError):
                render(bad, False)
        for text in ["", "aa"]:
            with self.assertRaises(ValueError):
                replace_once(text, "a", "b")

    def test_trace_fields(self):
        assignment = dict(assignmentType="variable", sourceLocation={"function": "main"},
                          lhs="acc", value={"binary": "10000000"})
        self.assertEqual(c_input(32, [assignment]), "20 00 00 00 80 00 00 00")
        signals = [{"name": "acc", "data": ["", "10000000", "00000000"]},
                   {"name": "c", "wave": "41."}, {"name": "flags.d10a.q", "wave": "044"}]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "model.json"
            path.write_text(json.dumps({"signal": signals}))
            self.assertEqual(rtl_input(46, path, False), "2e 00 00 00 80 00 01 00")
            self.assertEqual(rtl_input(32, path, True), "20 00 00 00 80 00 00 00")
