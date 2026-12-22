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

    def test_return_context_and_certificate_damage(self):
        from tools import trainer_context as ctx

        image = bytearray([0x3B]) * SIZE
        # The callee returns zero with W1 set. The caller must take BW1.
        image[:5] = bytes.fromhex("31 00 20 2d 40")
        image[0x2020:0x2023] = bytes.fromhex("20 00 3b")
        states, exits, roles = ctx.solve(image)
        self.assertTrue(roles[0x40])
        self.assertFalse(roles[5])
        self.assertIn((3, 0), states)
        if not ctx.CHECK.exists():
            self.skipTest("make trainer-rom-smoke")

        def accepted():
            data = ctx.encode(states, exits, roles)
            result = subprocess.run(
                [ctx.CHECK],
                input=image + data,
                capture_output=True,
                timeout=10,
                check=False,
            )
            return result.returncode == 0

        self.assertTrue(accepted())
        roles[0x40] = 0
        self.assertFalse(accepted())
        roles[0x40] = 1
        del exits[0x2020, 8192]
        self.assertFalse(accepted())

    def test_nibble_tracking_and_unknown_write(self):
        from tools import trainer_context as ctx

        mem = ctx.write(ctx.TOP, 27, 0, 1 << 0x91)
        mem = ctx.write(mem, 27, 1, 1 << 3)
        self.assertEqual(ctx.read(mem, 27, 0), 1 << 0x93)
        self.assertEqual(ctx.write(mem, None, 1, 1), ctx.TOP)

    def test_edited_recording_and_checksum_control(self):
        from tools import trainer_routes as routes

        original = bytes(4089)
        with patch.object(block, "record", return_value=original):
            case = {"source": "cold", "change": [41, 0xF0, 88, 3, 1]}
            edited = routes.materialize(case)
            self.assertEqual((edited[41], edited[88], edited[-1]), (240, 3, 243))
            case["change"][-1] = 0
            self.assertEqual(routes.materialize(case)[-1], 0)
            case["change"][2] = 87
            with self.assertRaises(ValueError):
                routes.materialize(case)

    def test_keyboard_reader_requires_exact_committed_bus_event(self):
        from tools import trainer_keyboard_routes as keyboard

        raw = f"M 9 L 0041 {rom()[0x41]:02x}\nR 9 0059 26 -> 005a\n".encode()
        self.assertEqual(keyboard.extract(raw, [[9, "L", 65]]), [[9, "L", 65, 89]])
        for sample in ([10, "L", 65], [9, "A", 65], [9, "L", 64]):
            with self.assertRaises(ValueError):
                keyboard.extract(raw, [sample])
        with self.assertRaises(ValueError):
            keyboard.extract(raw.splitlines()[0], [[9, "L", 65]])

    def test_keyboard_overlap_and_guard_boundaries(self):
        from tools import trainer_keyboard_routes as keyboard

        may = bytearray(SIZE)
        for h in keyboard.reviewed():
            for _, tag, i, _ in h["events"]:
                may[i] |= {"O": 1, "A": 2, "L": 4}[tag]
        with patch.object(keyboard, "load", return_value=keyboard.reviewed()):
            complete, bounded = bytearray(SIZE), bytearray(SIZE)
            chosen = keyboard.checked(may, complete, bounded)
            self.assertEqual(chosen[0x6CB]["id"], "07df")
            self.assertEqual((complete[0x6CB], bounded[0x6CB]), (1, 0))
            self.assertEqual((complete[0x7DD], bounded[0x7DD]), (0, 4))
            self.assertEqual(complete[0x7DF], 4)
            self.assertFalse(any(c and b for c, b in zip(complete, bounded)))
            may[0x6CB] = 0
            with self.assertRaises(ValueError):
                keyboard.checked(may, bytearray(SIZE), bytearray(SIZE))
