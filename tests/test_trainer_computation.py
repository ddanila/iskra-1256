"""Held-out RECORD programs and deliberate gaps in the evidence."""

import unittest

from tools import trainer_program as lab
from tools.trainer import prepare
from tools.trainer_cases import algol, fortran
from tools.trainer_computation import inspect
from tools.trainer_program_inspect import inspect_block, render


class Computation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prepare()

    def playback(self, source, wide=False):
        item, block = lab.record(
            "a" if source.startswith("BEGIN") else "f", "held-compute", source
        )
        key = item["id"]
        (lab.OUT / (key + ".block")).write_bytes(block)
        play, after = lab.run(
            "play-" + key,
            "<TAPE>" + ("<D-RUN>" if wide else "") + "<DISPLAY>",
            block,
            True,
            compute=True,
        )
        self.assertEqual(block, after)
        self.assertIn("!0017 STOP", play["output"])
        return block, inspect(key, {"playback": play})

    def test_return_and_incomplete_stack(self):
        block, r = self.playback(
            algol("A:=H(7)", "REAL A;REAL PROCEDURE H(T);VALUE T;REAL T;H:=T+2;")
        )
        static = inspect_block(block)
        self.assertEqual(static["callSites"][0]["name"], "H")
        self.assertNotIn("calls", static)
        (call,) = r["calls"]
        self.assertEqual(call["value"], "9")
        self.assertIn("result 9", "\n".join(render(r)))
        run = r["execution"]
        run["stackReads"].remove(call["bindings"][0]["stackReads"][0])
        self.assertFalse(
            inspect_block(block, {"x": run})["calls"][0]["completeBindings"]
        )
        run["stackReads"].remove(call["returnReads"][1])
        self.assertNotIn("exit", inspect_block(block, {"x": run})["calls"][0])

    def test_distinct_activations(self):
        _, r = self.playback(
            algol("A:=H(3)+H(7)", "REAL A;REAL PROCEDURE H(T);VALUE T;REAL T;H:=T+2;")
        )
        self.assertEqual([x["value"] for x in r["calls"]], ["5", "9"])
        self.assertEqual([x["id"] for x in r["calls"]], [1, 2])

    def test_mixed_units(self):
        _, r = self.playback(
            fortran("A=5.\nCALL P(A)") + "$\nPROCEDURE P(X);REAL X;X:=X+2;$"
        )
        self.assertEqual([u["language"] for u in r["units"]], ["FORTRAN", "ALGOL"])
        self.assertEqual(r["updates"][-1]["formal"], "X")
        self.assertEqual(r["updates"][-1]["value"], "7")

    def test_expression_evidence(self):
        block, r = self.playback(algol("A:=7+(5-2)*6"))
        self.assertEqual(
            inspect_block(block)["expressions"][0]["tree"]["text"], "7+(5-2)*6"
        )
        self.assertEqual(
            [(o["op"], o["value"]) for o in r["operations"]],
            [("-", "3"), ("*", "18"), ("+", "25")],
        )
        run = r["execution"]
        run["samples"].remove(r["operations"][1]["entry"])
        self.assertEqual(
            [o["op"] for o in inspect_block(block, {"x": run})["operations"]],
            ["-", "+"],
        )

    def test_precision_and_ambiguity(self):
        source = algol("A:=5/6")
        block, short = self.playback(source)
        other, wide = self.playback(source, True)
        self.assertEqual(block, other)
        self.assertEqual(short["operations"][0]["value"], "0.833333")
        self.assertEqual(wide["operations"][0]["value"], "0.833333333333")
        with self.assertRaisesRegex(ValueError, "multiple matching"):
            inspect_block(block, {"one": short["execution"], "two": wide["execution"]})

    def test_comparison(self):
        _, r = self.playback(algol("A:=IF 2=3 THEN 4 ELSE 5"))
        self.assertEqual(r["decisions"][0]["outcome"], "false")
        self.assertIs(r["operations"][0]["value"], False)
