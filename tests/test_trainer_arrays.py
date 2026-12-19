"""Held-out keyboard programs and missing-evidence cases for the array inspector."""

import unittest
from copy import deepcopy

from tools import trainer_program as lab
from tools.trainer import prepare
from tools.trainer_arrays import transfers
from tools.trainer_cases import algol, fortran
from tools.trainer_control import number
from tools.trainer_program_inspect import inspect_block, render


class TrainerArrays(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prepare()

    def playback(self, source, wide=False):
        lang = "a" if source.startswith("BEGIN") else "f"
        _, block = lab.record(lang, "held-array", source)
        keys = "<TAPE>" + ("<D-RUN>" if wide else "") + "<DISPLAY>"
        item, after = lab.run("held-array", keys, block, True)
        self.assertEqual(block, after)
        lines = item["output"].splitlines()
        self.assertEqual(lines[-1], "!0017 STOP")
        run = lab.execution_record(block, lines[-2], lab.display_events("held-array"))
        return block, inspect_block(block, {"held": run})

    def test_asymmetric(self):
        for src, bounds, offset in [
            (
                algol("X[0,4]:=9;A:=X[0,4]", "ARRAY X[-1:1,3:4];REAL A;"),
                [[-1, 1], [3, 4]],
                3,
            ),
            (fortran("DIMENSION X(3,2)\nX(2,2)=9.\nA=X(2,2)"), [[1, 3], [1, 2]], 4),
        ]:
            with self.subTest(bounds=bounds):
                block, r = self.playback(src)
                static = inspect_block(block)["arrays"][0]
                self.assertEqual(static["bounds"], bounds)
                self.assertNotIn("base", static)
                a = r["arrays"][0]
                self.assertEqual(a["storageBytes"], 24)
                self.assertEqual(
                    [e["address"] for e in r["arrayEvents"]],
                    [a["base"] + 4 * offset] * 2,
                )
                self.assertEqual([e["value"] for e in r["arrayEvents"]], ["9", "9"])
                self.assertIn("array-read", "\n".join(render(r)))

    def test_precision(self):
        self.assertEqual(number(bytes.fromhex("12345678901280")), "-1.23456789012")
        _, r = self.playback(
            algol("X[65]:=3.125;A:=X[65]", "ARRAY X[1:65];REAL A;"), True
        )
        for e in r["arrayEvents"]:
            self.assertEqual(e["address"], r["arrays"][0]["base"] + 448)
            self.assertEqual(len(e["transfer"]), 7)
        self.assertEqual([e["value"] for e in r["arrayEvents"]], ["3.125", "3.125"])

    def test_incomplete(self):
        block, r = self.playback(algol("X[2]:=8;A:=X[2]", "ARRAY X[1:4];REAL A;"))
        run = r["execution"]
        self.assertEqual(len(r["arrayEvents"]), 2)
        run["arrayReads"].remove(r["arrayEvents"][-1]["transfer"][1])
        self.assertEqual([e["kind"] for e in transfers(r)], ["array-write"])
        run["writes"].remove(r["arrays"][0]["allocation"][0])
        self.assertEqual(inspect_block(block, {"held": run})["arrayEvents"], [])
        with self.assertRaisesRegex(ValueError, "no matching block"):
            inspect_block(block[:-1] + bytes([block[-1] ^ 1]), {"held": run})

    def test_ownership(self):
        _, r = self.playback(algol("X[1]:=5;A:=X[1]", "ARRAY X[1:4];REAL A;"))
        a = deepcopy(r["arrays"][0])
        a.update(name="Y", boundsAddress=a["boundsAddress"] - 8)
        r["arrays"].append(a)
        self.assertEqual(list(transfers(r)), [])

    def test_corrupt_declaration(self):
        _, block = lab.record(
            "a", "bad-array", algol("X[2]:=8;A:=X[2]", "ARRAY X[1:4];REAL A;")
        )
        tag = inspect_block(block)["arrays"][0]["tag"]
        damaged = bytearray(block)
        damaged[lab.tape.ADDRESSES.index(tag + 1)] = 0x12
        damaged[-1] = lab.checksum(damaged)
        r = inspect_block(damaged)
        self.assertEqual(r["arrays"], [])
        self.assertTrue(
            any(f["kind"] == "raw" and f["ram"] == tag for f in r["fields"])
        )

    def test_conditional_repeated_reads(self):
        _, r = self.playback(
            algol(
                "X[1]:=3;A:=0;FOR I:=1,2 DO IF I>1 THEN A:=X[1]+X[1]",
                "REAL A;INTEGER I;ARRAY X[1:2];",
            )
        )
        write, left, right = r["arrayEvents"]
        self.assertEqual(write["value"], "3")
        first, second = r["loops"][0]["iterations"]
        self.assertNotIn("arrayEvents", first)
        self.assertEqual(second["arrayEvents"], [left["step"], right["step"]])
        self.assertEqual([d["outcome"] for d in r["decisions"]], ["false", "true"])
        for read in (left, right):
            self.assertEqual(read["decisions"], [r["decisions"][1]["step"]])
            self.assertEqual(read["value"], "3")

    def test_boolean_displacement(self):
        _, r = self.playback(
            algol("X[2]:=TRUE;A:=IF X[2] THEN 1 ELSE 0", "BOOLEAN ARRAY X[1:3];REAL A;")
        )
        a = r["arrays"][0]
        self.assertEqual(a["storageBytes"], 3)
        self.assertEqual(
            [e["kind"] for e in r["arrayEvents"]], ["array-address-mismatch"] * 2
        )
        for e in r["arrayEvents"]:
            self.assertEqual(e["predicted"], a["base"] + 1)
            self.assertEqual(e["address"], a["base"] + 4)
            self.assertEqual(e["hex"], "01")
