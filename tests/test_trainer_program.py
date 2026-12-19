"""The inspector only receives bytes, even for programs outside the corpus."""

import hashlib
import unittest

from tools.trainer import prepare
from tools.trainer_cases import expression
from tools.trainer_program import changes, checksum, record, run
from tools.trainer_program_inspect import inspect_block


class TrainerProgram(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prepare()
        cls.base = record("a", "control", expression("a", "9+3"))[1]

    def assignments(self, data):
        report = inspect_block(data)
        self.assertEqual(
            "".join(f["hex"] for f in report["fields"]),
            next(r["hex"] for r in report["regions"] if r["kind"] == "translated"),
        )
        return [f["text"] for f in report["fields"] if f["kind"] == "assignment"]

    def test_unseen_expressions_without_input(self):
        for lang, op in (("a", ":="), ("f", "=")):
            for expr in ("42-11", "(7+5)*2", "1+0"):
                data = bytearray(record(lang, "held", expression(lang, expr))[1])
                data[0x4A0:-1] = bytes(len(data) - 1 - 0x4A0)
                data[-1] = checksum(data)
                self.assertEqual(self.assignments(data), ["A" + op + expr])

    def test_independent_bytes(self):
        other = record("a", "other", expression("a", "9+4"))[1]
        self.assertEqual(
            [d["ram"] for d in changes(self.base, other)], [0xC2, 0x4B3, None]
        )
        for offset, result, text in [(0xBA, 13, 3), (0x4AB, 12, 4)]:
            data = bytearray(self.base)
            data[offset] = 52
            report = inspect_block(data)
            self.assertFalse(report["checksum"]["valid"])
            self.assertIn(f"9+{text}", report["relocatedInput"])
            self.assertEqual(self.assignments(data), [f"A:=9+{result - 9}"])
            item, medium = run("checksum", "<TAPE><DISPLAY>", data)
            self.assertEqual(medium, data)
            self.assertIn("!0145 ERROR", item["output"])
            self.assertIn(f"A={result}.0000", item["output"])

    def test_unknowns_and_boundaries(self):
        for data in (b"", self.base[:-1], self.base + b"\0"):
            with self.assertRaises(ValueError):
                inspect_block(data)
        data = bytearray(self.base)
        data[0xB9] = 0xFE
        data[-1] = checksum(data)
        self.assertEqual(self.assignments(data), [])
        self.assertTrue(
            any(
                f["kind"] == "raw" and f["hex"] == "fe"
                for f in inspect_block(data)["fields"]
            )
        )
        data[0x7A:0x7C] = b"\xff\xff"
        self.assertIsNone(inspect_block(data)["language"])

    def test_trace_identity(self):
        with self.assertRaisesRegex(ValueError, "no matching block"):
            inspect_block(
                self.base, {"other": {"blockSha256": hashlib.sha256(b"").hexdigest()}}
            )
