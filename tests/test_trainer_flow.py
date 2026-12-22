"""Independent, cold RECORD examples outside the control-flow corpus."""

import unittest

from tools import trainer_program as lab
from tools.trainer import prepare
from tools.trainer_cases import algol, fortran
from tools.trainer_control import completed_stores, number
from tools.trainer_program_inspect import inspect_block, render


class ControlFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prepare()

    def playback(self, source):
        lang = "a" if source.startswith("BEGIN") else "f"
        _, block = lab.record(lang, "held-flow", source)
        item, after = lab.run("held-flow", "<TAPE><DISPLAY>", block, True)
        self.assertEqual(block, after)
        lines = item["output"].splitlines()
        self.assertEqual(lines[-1], "!0017 STOP")
        observations = lab.execution_record(
            block, lines[-2], lab.display_events("held-flow")
        )
        return block, inspect_block(block, {"anonymous": observations})

    def test_numeric(self):
        for raw, want in [
            ("00000040", "0"),
            ("000000c0", "-0"),
            ("12345002", "123.45"),
            ("100000ff", "-0.1"),
            ("fa000000", None),
            ("00000000", None),
        ]:
            self.assertEqual(number(bytes.fromhex(raw)), want)

    def test_list_and_incomplete_store(self):
        block, r = self.playback(
            algol("A:=0;FOR I:=2,3,5 DO A:=A+I", "INTEGER I;REAL A;")
        )
        self.assertEqual(r["controls"][0]["spec"], "2,3,5")
        self.assertEqual(
            [u["value"] for u in r["updates"]], ["0", "2", "2", "3", "5", "5", "10"]
        )
        self.assertEqual(len(r["loops"][0]["iterations"]), 3)
        for saved in r["loops"][0]["savedCursors"]:
            self.assertEqual(
                [e["ram"] for e in saved["writes"]],
                [e["ram"] for e in reversed(saved["reads"])],
            )
        stores = r["updates"][-1]["stores"]
        v = [{"name": "A", "tag": 0xB9, "link": stores[0]["ram"]}]
        self.assertEqual(list(completed_stores(v, stores[:-1])), [])
        self.assertEqual(list(completed_stores(v, stores[1:])), [])
        self.assertEqual(next(iter(completed_stores(v, stores)))["value"], "10")
        self.assertNotIn("updates", inspect_block(block))
        self.assertNotIn("I:=2  →  I:=2", "\n".join(render(r)))

    def test_mixed_list_cursor_reuse(self):
        for spec, last in [("1 STEP 1 UNTIL 3,7", 0xDB), ("7,1 STEP 1 UNTIL 3", 0xD3)]:
            with self.subTest(spec=spec):
                _, report = self.playback(
                    algol(f"A:=0;FOR I:={spec} DO A:=A+I", "INTEGER I;REAL A;")
                )
                (loop,) = report["loops"]
                saved = loop["savedCursors"]
                self.assertEqual([s["cursor"] for s in saved], [0xC9, 0xCD, last])
                self.assertLess(
                    saved[0]["reads"][-1]["step"], saved[2]["writes"][0]["step"]
                )

    def test_nonunit_do(self):
        block, r = self.playback(fortran("A=0.\nDO 2I=2,7,2\n2A=A+I"))
        self.assertEqual(
            [u["value"] for u in r["updates"] if u["name"] == "I"], ["2", "4", "6", "8"]
        )
        self.assertEqual(len(r["loops"][0]["iterations"]), 3)
        for saved in r["loops"][0]["savedCursors"]:
            self.assertEqual(
                [e["ram"] for e in saved["writes"]],
                [e["ram"] for e in reversed(saved["reads"])],
            )
        self.assertEqual(r["updates"][-2]["value"], "12")
        changed = bytearray(block)
        pos = r["controls"][0]["selectors"][0]
        changed[lab.tape.ADDRESSES.index(pos)] = 0x94
        changed[-1] = lab.checksum(changed)
        self.assertEqual(inspect_block(changed)["controls"], [])
        with self.assertRaisesRegex(ValueError, "no matching block"):
            inspect_block(changed, {"old": r["execution"]})

    def test_equal_output_different_paths(self):
        paths = []
        for i in [3, 5]:
            _, r = self.playback(algol(f"IF {i}>4 THEN A:=8 ELSE A:=8"))
            self.assertEqual([u["value"] for u in r["updates"]], ["8"])
            (decision,) = r["decisions"]
            paths.append(decision["outcome"])
            self.assertEqual(decision["reads"][-1]["ram"], decision["destination"])
        self.assertEqual(paths, ["false", "true"])

    def test_arithmetic_if(self):
        _, r = self.playback(
            fortran("A=-3.\nIF(A)2,3,4\n2A=8.\nGO TO5\n3A=6.\nGO TO5\n4A=4.\n5CONTINUE")
        )
        self.assertEqual([d["outcome"] for d in r["decisions"]], ["negative"])
        self.assertEqual([u["value"] for u in r["updates"]], ["-3", "8"])
