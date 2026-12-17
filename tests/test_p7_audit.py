"""Small independent fixtures for replay, effects and bounds."""

import subprocess
import unittest
from pathlib import Path


class Audit(unittest.TestCase):
    def probe(self, program, changes, cold=False, entry=0):
        rom = bytearray(16384)
        valid = bytearray([1] * 16384)
        rom[entry : entry + len(program)] = bytes(program)
        # Keep the guard independent of the altered byte.
        valid[entry + len(program)] = 0
        for pc, _ in changes:
            valid[pc] = 2
        lines = [
            f"4 0 0 0 0 {entry} 0 0 {len(changes)}",
            *(f"{pc} {v} 0 0" for pc, v in changes),
        ]
        result = subprocess.check_output(
            [Path("build/p7/audit/runner")],
            input=("\n".join(lines) + "\n").encode() + rom + valid,
            env={"P7_COLD": "1"} if cold else {},
            timeout=10,
        )
        return [
            list(map(int, r.split()[1:]))
            for r in result.splitlines()
            if r.startswith(b"T ")
        ]

    def test_synthetic_jump_and_guard(self):
        rows = self.probe([0x2F, 0x9A], [(0x21F8, 0x2B), (0x21F9, 0x1A)], entry=0x21F8)
        self.assertEqual(rows[0][3], 4)
        self.assertEqual(rows[1][2:7], [0, 0, 0, 0, 1])
        self.assertEqual(rows[1][7:12], [0x21F8, 0x211A, 0, 0x219A, 0])

    def test_checkpoint_mutations(self):
        # Load 1, mask low bit, then stop at a hole. Make the mask
        # irrelevant, clear the result, introduce a trap, or jump to self.
        program = [0x23, 1, 0x21, 1]
        changes = [(3, 3), (3, 0), (2, 0x2A), (2, 0x2F)]
        for cold in [False, True]:
            rows = self.probe(program, changes, cold)
            self.assertEqual(rows[0][2:7], [0] * 5)
            if not cold:
                self.assertEqual(rows[1][6:12], [2, 2, 4, 0, 4, 1])
            self.assertEqual(rows[2][3], 4)
            self.assertEqual(rows[3][5], 1)

    def test_visible_output(self):
        # Select display, emit 41. Changing the literal changes one device byte.
        code = [0x23, 5, 0x27, 0x29, 0x20, 2, 0x23, 0x41, 0x27, 0x23, 9, 0x29]
        for cold in [False, True]:
            row = self.probe(code, [(7, 0x42)], cold)[0]
            self.assertEqual(row[2], 1)
            self.assertEqual(row[13:15], [0x41, 0x42])
