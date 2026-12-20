import unittest
from unittest.mock import patch

from tools import rtl_search as search


class DiscoveryTests(unittest.TestCase):
    def test_page_wrap_and_distinct_roms(self):
        rom = bytearray(16384)
        rom[0x1FF] = 44
        rom[0x100] = 0x23
        events = {
            ("P", 511),
            ("E", 511, 0x101),
            ("E", 511, 0x123),
            ("T", 511, 0x101, 0),
        }
        seen = search.points("p7", rom, events)
        self.assertEqual(
            seen,
            {
                "p7 opcode 2c",
                "p7 retire 01ff",
                "p7 branch 01ff taken",
                "p7 branch 01ff skipped",
                "p7 lookup 0101",
            },
        )
        self.assertFalse(seen & search.points("trainer", rom, events))
        rom[0x100] = 1
        self.assertFalse(any("branch" in p for p in search.points("p7", rom, events)))

    def test_minimize_preserves_order(self):
        self.assertEqual(
            search.minimize(
                list("xaabycz"), lambda s: "abc" in "".join(s).replace("y", "")
            ),
            list("abc"),
        )

    def test_fast_goal_requires_rtl_witness(self):
        row = {
            "name": "example",
            "contacts": ["01"],
            "image": "p7",
            "gain": ["p7 retire 0001"],
        }
        with (
            patch.object(search, "fast", return_value=(set(row["gain"]), set(), b"ok")),
            patch.object(search.rtl, "run", return_value=b"ok"),
            patch.object(search.coverage, "check_addresses"),
            patch.object(search.coverage, "observations", return_value={"fetch 0001"}),
            self.assertRaisesRegex(ValueError, "missing RTL goals"),
        ):
            search.replay(row, False)
