import unittest

from tools.expanded import check_role, recovered_starts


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
