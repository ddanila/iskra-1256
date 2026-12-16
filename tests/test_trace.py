import unittest
from tools.boot_dependencies import dependencies
from tools.rom_map import runs
from tools.instruction_map import instructions
from tools.boot_report import report


class TraceTests(unittest.TestCase):
    def test_branch_dependency_requires_matching_projection(self):
        read = dict(address="0200", byte="24")
        literal = dict(address="0202", byte="21", write={"w1": "?"},
                       p3_projection=dict(known="db", m2="d3"))
        run = dict(reset=1, x1_30=0, captures=[read, literal, dict(address="0204", byte="2c")],
                   stop=dict(edge=60, status="P4_D5_condition", rgm="2c"))
        trial = dict(reset=1, x1_30=1, blocked_edge=60, rgm="2c", flag="W1",
                     hypothesis="1", projected_captures="0206:24")
        self.assertNotIn("flag", dependencies(run, [trial]))
        trial["x1_30"] = 0
        result = dependencies(run, [trial])
        self.assertEqual(result["unknown_accumulator_bits"], [2, 5])
        self.assertEqual(result["preceding_read_candidate"], read)
        literal["byte"] = "23"
        self.assertNotIn("unknown_accumulator_bits", dependencies(run, [trial]))

    def test_samples(self):
        rows = [dict(edge=i, address=addr, data="ab", events=flags, rgm="ab",
                     reset=0, x1_30=1, phase=0, period=0, request=1,
                     status="budget" if i == 6 else "step")
                for i, (addr, flags) in enumerate([
                    ("01ff", "0"), ("01ff", "1"), ("0100", "2"), ("0100", "1"),
                    ("0101", "2"), ("01ab", "c"), ("01ab", "1")])]
        run, = runs(rows)
        self.assertEqual(run["captures"][1]["operand"]["address"], "0101")
        self.assertEqual(run["transfers"], [{"from": "0100", "to": "01ab", "edge": 6}])
        with self.assertRaises(ValueError):
            list(runs(rows[:-1]))

    def test_map_keeps_memory_strobe_separate_from_address_load(self):
        rows = [dict(edge=i, address=addr, data="25", events=flags, rgm="25",
                     reset=1, x1_30=1, phase=0, period=0, request=1,
                     ao_n="da", ao_mask="ff", status="budget" if i == 4 else "step")
                for i, (addr, flags) in enumerate([
                    ("0102", "0"), ("0103", "1"), ("0103", "404"), ("0104", "2"),
                    ("0104", "800")])]
        item, = instructions(runs(rows))
        self.assertEqual(item["address"], "0102")
        self.assertEqual(item["ao_load"], dict(edge=2, raw="da", known="ff"))
        self.assertEqual(item["access_set_edge"], 4)
        self.assertEqual(item["boundary"]["address"], "0104")
        self.assertNotIn("next_capture", item)

    def test_listing_masks_unknown_bits_and_counts_only_captures(self):
        capture = dict(address="0010", byte="21", edge=3,
                       operand=dict(address="0011", byte="01"),
                       p3_projection=dict(mode="1b", m2="fe", f="00", known="01"))
        run = dict(reset=1, x1_30=1, captures=[capture, dict(capture, edge=27)],
                   transfers=[], stop=dict(edge=28, status="budget"))
        lines, coverage = report([run])
        self.assertIn("F=???????0", lines[1])
        self.assertEqual(coverage[0]["visits"], {"0010": 2})
        self.assertEqual(coverage[0]["latch_values"], ["21"])
