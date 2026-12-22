"""Small deterministic controls. No semantic archive or browser needed."""

import subprocess
import unittest
from unittest.mock import patch

from tools import trainer_block as block
from tools import trainer_explore as explore
from tools import trainer_reach as reach
from tools.trainer_closure import classify
from tools.trainer_rom import OUT, SIZE, rom


class TrainerClosure(unittest.TestCase):
    def setUp(self):
        # CALL page end. The alias wraps its page byte and reads a slot
        # which also serves as the CALL operand. Reset returns on an empty stack.
        image = bytearray([0x3B]) * SIZE
        image[0:2] = bytes([0, 255])
        image[255] = 0x38
        self.image = bytes(image)
        self.states, self.roles = reach.solve(self.image)

    def test_overlap_wrap_and_attempts(self):
        self.assertEqual(self.roles[0], 3)
        self.assertEqual(self.roles[1], 6)
        self.assertEqual(self.roles[256], 1)
        self.assertEqual(self.roles[254], 0)
        reach.check(self.image, self.states, self.roles, bytes(SIZE))
        for i in (0, 1, 2, 255, 256):
            with self.subTest(address=i), self.assertRaises(ValueError):
                roles = self.roles.copy()
                roles[i] = 0
                reach.check(self.image, self.states, roles, bytes(SIZE))

    def test_missing_state_or_observed_counterexample(self):
        for key in self.states:
            states = self.states.copy()
            del states[key]
            with self.assertRaises(ValueError):
                reach.check(self.image, states, self.roles, bytes(SIZE))
        seen = bytearray(SIZE)
        seen[254] = 4
        with self.assertRaises(ValueError):
            classify(seen, bytes(SIZE), self.roles)

    def test_bank_return_and_flag_pruning(self):
        image = bytearray([0x3B]) * SIZE
        # BANK, CALL $2020 then XOR zero with unknown return accumulator.
        image[:7] = bytes.fromhex("31 00 20 20 00 2d 40")
        states, roles = reach.solve(image)
        self.assertIn((0x2020, 8192), states)
        self.assertNotIn((0x20, 0), states)
        self.assertEqual(states[3, 0], (reach.ALL, 15))
        self.assertEqual(roles[0x40], 1)
        self.assertEqual(roles[7], 1)
        # OR $FF makes W1 false, preventing the target.
        image[3:5] = bytes.fromhex("22 ff")
        _, alt = reach.solve(image)
        self.assertFalse(alt[0x40])
        with self.assertRaises(ValueError):
            reach.check(image, states, alt, roles)

    def test_guard_does_not_hide_lookup(self):
        image = bytearray(self.image)
        image[0] = 0x2F
        image[1] = 0xFE
        image[0xFE] = 0x38
        image[0xFF] = 0xFF
        states, roles = reach.solve(image)
        self.assertEqual(roles[0], 5)
        self.assertEqual(roles[255], 2)
        self.assertNotIn((0xFF2F, 8192), states)

    def test_fault_is_one_recorded_byte(self):
        cfg = {"loadFrom": "p12-record-cold", "xorByte": {"offset": 41, "mask": 128}}
        base = {"id": "control", "image": "trainer", "p12": cfg}
        with patch.object(block, "record", return_value=bytes(4089)):
            self.assertEqual(
                block.input_block(base), bytes(41) + bytes([128]) + bytes(4047)
            )
        for change in (
            {"badChecksum": True},
            {"flipBit": {"offset": 1, "bit": 2}},
            {"xorByte": {"offset": 4088, "mask": 2}},
            {"xorByte": {"offset": 41, "mask": 0}},
        ):
            with self.assertRaises(ValueError):
                block.settings({**base, "p12": cfg | change})

    @unittest.skipUnless((OUT / "certificate").exists(), "make trainer-rom-smoke")
    def test_actual_cpu_rejects_missing_lookup(self):
        states, roles = reach.solve(rom())
        reach.certificate(rom(), states, roles)
        roles[5] &= ~4
        with self.assertRaises(subprocess.CalledProcessError):
            reach.certificate(rom(), states, roles)

    @unittest.skipUnless(explore.ENGINE.exists(), "make trainer-rom-smoke")
    def test_repeated_state_is_not_a_completed_session(self):
        keys = next(
            p.case.stream()
            for p in explore.trainer_prefixes.examples()
            if p.case.name == "route-main-early"
        )
        with patch.object(explore, "baseline", return_value=bytes(SIZE)):
            row = explore.batch([keys])[0]
            self.assertEqual(row["status"], "cycle")
            self.assertEqual(row["found"][0x2DAA], 1)
            self.assertEqual(row["found"][0x2DAB], 2)

    @unittest.skipUnless(explore.ENGINE.exists(), "make trainer-rom-smoke")
    def test_snapshot_matches_cold(self):
        inputs = [["01"], ["01", "02"], ["01", "03"], ["01"], ["reset", "53"]]
        with patch.object(explore, "baseline", return_value=bytes(SIZE)):
            results = explore.batch(inputs)
            self.assertGreater(results[1]["shared"], 0)
            for keys, row in zip(inputs, results):
                cold = explore.batch([keys])[0]
                for field in ("status", "pc", "retired", "found", "alerts"):
                    self.assertEqual(cold[field], row[field])
            self.assertEqual(results[0]["status"], "wait")
            self.assertEqual(results[0]["found"][5] & 4, 4)
