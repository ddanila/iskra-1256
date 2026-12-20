import unittest

from tools.assembler import bounded_starts
from tools.expanded import check_bounded_operands, check_role, recovered_starts


class TrainerRecovery(unittest.TestCase):
    def test_instruction_and_data_boundaries(self):
        starts = recovered_starts()
        self.assertEqual(len(starts), 886)
        self.assertEqual(starts[0x115], 2)
        self.assertEqual(starts[0x125], 1)
        self.assertNotIn(0x126, starts)
        self.assertNotIn(0x950, starts)
        self.assertEqual(starts[0x94F], 2)

    def test_only_exact_witnessed_roles(self):
        check_role("124", {0: 0}, 0, 1)
        for roles, owners in [
            ("0", {0: 0}),
            ("1", {}),
            ("2", {0: 0}),
            ("4", {0: 0}),
            ("5", {0: 0}),
        ]:
            with self.assertRaises(ValueError):
                check_role(roles, owners, 0, 1)

    def test_return_operand_has_both_readings(self):
        rom = bytearray(16384)
        rom[0x2D9F:0x2DA2] = bytes.fromhex("2c 9c 8e")
        rom[0x372F:0x3733] = bytes.fromhex("23 6a 02 44")
        lines = {
            0x2D9F: "BNW1 find_return_boundary ; ordinary branch",
            0x2DA0: "ADD.L [A4] ; alternate entry",
            0x2DA1: "ADD name_tag ; common path",
            0x372F: "ADDI $6A ; ordinary constant",
            0x3730: "SUBK 3 ; alternate entry",
            0x3731: "CALL append_pair ; common path",
        }
        names = {0x2DA0: "add_digit_before_scope_test", 0x3730: "use_pair_at_page_end"}
        boundaries = bounded_starts("trainer").copy()

        def verify():
            return check_bounded_operands(rom, lines.get, names, boundaries)

        self.assertEqual(verify(), {0x2DA0, 0x3730})
        for addr, old in lines.items():
            with self.subTest(address=hex(addr)):
                lines[addr] = ".byte $9C"
                with self.assertRaisesRegex(ValueError, "changed shared operand"):
                    verify()
                lines[addr] = old
        rom[0x2DA0] ^= 1
        with self.assertRaisesRegex(ValueError, "2DA0"):
            verify()
        rom[0x2DA0] ^= 1
        del boundaries[str(0x2DA0)]
        with self.assertRaisesRegex(ValueError, "2DA0"):
            verify()
