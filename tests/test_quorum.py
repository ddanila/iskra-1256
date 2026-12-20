"""Checks of the comparator that need no firmware, Bazel or simulators."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools import quorum as q


class Quorum(unittest.TestCase):
    def test_stack_projection(self):
        from tools.quorum_flow import advance, rtl
        self.assertEqual(advance(0x12ff, 1), 0x1200)
        history = {}
        _, result, live = rtl("0 01 104 0 07 0 1 1 2 2 12fe 12ff 12ff", history, 0)
        self.assertEqual(result["stack"], {1: 0x1200})
        _, result, live = rtl("0 3b 1200 0 07 0 1 0 2 1 104 12ff", history, live)
        self.assertEqual((live, result["stack"], history), (0, {}, {1: 0x12ff}))
        with self.assertRaisesRegex(ValueError, "physical stack"):
            rtl("0 3b 1200 0 07 0 1 0 0 1 104", history, live)

    def test_lookup_overlap(self):
        from tools.quorum_flow import initial, request
        for op, acc, expected in [(0x30, 254, 0x30), (0x38, 255, 0x23), (0x26, 255, 0x26)]:
            state = initial((0x1fff, 0, acc, 0))
            row = request(state, {0x1fff: op, 0x1f00: 0x23})
            self.assertEqual(row[:5], bytes([1, op, 0x23, expected, 7]))
        self.assertEqual(request(state, {0x1fff: 0x30})[4], 1)

    def test_verdicts(self):
        for inputs, expected in [
            ((0, 0, 0), "unanimous"),
            ((1, 0, 0), "c_outlier"),
            ((0, 1, 0), "rattle_outlier"),
            ((0, 0, 1), "rtl_outlier"),
            ((1, 2, 3), "all_different"),
            ((0, 0, None), "unknown"),
            ((0, 0), "two_way"),
            ((1, 0), "pair_mismatch"),
        ]:
            self.assertEqual(q.verdict(inputs), expected)

    def test_framing(self):
        for size in (0, 7, 9):
            with self.assertRaises(ValueError):
                q.unpack(bytes(size), 8, 1)

    def test_equal_target_is_ambiguous(self):
        row = bytes([46, 1, 0, 255, 1, 0, 0, 0])
        result = bytes(8)
        self.assertNotIn("taken", dict(q.observations(row, result, result, bytes(6))))

    def test_invalid_digits(self):
        row = bytearray([1, 61, 7, 0, 0, 0, 0] + [0] * 24)
        row[8] = 255
        self.assertTrue(q.valid(row))
        row[-1] = 0x0A
        self.assertFalse(q.valid(row))
        for _, observed in q.observations(row, bytes(14), bytes(22), None):
            self.assertEqual(len(observed), 2)

    def test_stale_model(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "model"
            path.write_bytes(b"fixture")
            with self.assertRaisesRegex(ValueError, "stale"):
                q.verify(path)
            with (
                patch.object(q, "fingerprint", return_value="stale"),
                patch.object(q, "digest", return_value=json.loads(q.PIN.read_text())["sha256"]),
                self.assertRaisesRegex(ValueError, "stale"),
            ):
                q.verify(path)

    def test_case_and_review(self):
        row = bytes([32, 1, 2, 3, 4, 0, 0, 0])
        output = [bytes(8), bytes(8), [0, None, 0, 0, 0, 0]]
        with (
            TemporaryDirectory() as folder,
            patch.object(q, "OUT", Path(folder)),
            patch.object(q, "identity", return_value={"iskra": "i", "core": "c", "model": "m"}),
        ):
            runner = q.Runner(None, "logic")
            runner.exceptions = []
            with self.assertRaisesRegex(ValueError, "quorum-replay"):
                runner.compare(row, output, ["previous"])
            case = json.loads(next(Path(folder).glob("case-*.json")).read_text())
            self.assertEqual(case["history"], ["previous"])
            self.assertEqual(case["row"], row.hex())
            self.assertEqual(case["differences"]["w1"]["verdict"], "unknown")
            runner.exceptions = [{"reason": "test", "question": "fixture", "case": case["differences"]["w1"]}]
            runner.compare(row, output)
            self.assertEqual(runner.used, {0})
            output[2][1] = 1
            with self.assertRaises(ValueError):
                runner.compare(row, output)

    def test_adapter_independence(self):
        for source in ("cosim/quorum.c", "cosim/quorum.sv", "cosim/rattle.c"):
            text = Path(source).read_text()
            self.assertNotIn("ref_", text)
            self.assertNotIn("reference.", text)
