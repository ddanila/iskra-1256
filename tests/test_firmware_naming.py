import unittest

from tools.firmware_naming import check_literals, literal, verify_messages
from tools.semantic_review import label_sites, note_at, source_note


class NamingTest(unittest.TestCase):
    def test_contract_continuation_keeps_the_immediate_target(self):
        self.assertEqual(
            source_note(
                ["; Contract · Save B2.", ";   Return", ";   via RET.", "save_header:"],
                0,
            ),
            ("Save B2. Return via RET.", "save_header:"),
        )
        self.assertEqual(
            source_note(["; Entry · Use the operand.", ".overlap $0808"], 0),
            ("Use the operand.", ".overlap $0808"),
        )
        for separator in ["", "; unrelated", "; Entry · Other", "    RET"]:
            self.assertEqual(
                source_note(["; Entry · First", separator, "later:"], 0)[1],
                separator,
            )
        with self.assertRaisesRegex(ValueError, "empty source note"):
            source_note(["; Entry · First", ";   ", "later:"], 0)

    def test_source_notes_follow_the_assembled_local_label(self):
        def label(parent, line, pc):
            return {
                "type": "label",
                "name": parent + ".READY",
                "value": pc,
                "at": {"file": "scan.asm", "line": line},
            }

        sites = label_sites([label("POLL", 3, 0x62), label("WRITE", 5, 0xA1)])
        lines = [
            "; Entry · Wait.",
            ";   Then return.",
            ".ready:",
            "; Entry · Emit.",
            ".ready:",
        ]
        for offset, expected in [(0, 0x62), (3, 0xA1)]:
            _, target, line = note_at(lines, offset)
            self.assertEqual(sites["scan.asm", line, target], expected)
        self.assertNotIn(("scan.asm", 2, ".ready:"), sites)
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            label_sites([label("POLL", 3, 0x62), label("WRITE", 3, 0xA1)])

    def test_local_scope_and_wrappers(self):
        for label in [
            "editor_add_06",
            "loop.add_l_a3",
            "invoke_copy",
            "resume_st_b4",
            "branch_0950",
            "entry_23CD",
            "L0808",
            "_L0F00",
            "resume_dispatch_to_page_08",
            "scope.loc_A001",
        ]:
            self.assertTrue(literal(label), label)
        for label in [
            "set_free_memory_message_length",
            "test_transfer_count",
            "add_pointer_pairs",
        ]:
            self.assertFalse(literal(label), label)

    def test_allowance_bound_to_address_and_spelling(self):
        allowed = {"0123": "addi_09"}
        self.assertEqual(check_literals({0x123: "loop.addi_09"}, allowed), [0x123])
        for names in [{0x124: "addi_09"}, {0x123: "addi_08"}, {}]:
            with self.assertRaises(ValueError):
                check_literals(names, allowed)

    def test_requires_returning_witness_from_right_caller(self):
        with self.assertRaisesRegex(ValueError, "1A1D"):
            verify_messages({0x52A: [[0, 0x1A12, [[0x1C, 255, 17]]]]})
