import unittest
from types import SimpleNamespace
from unittest.mock import patch

from tools import rtl_batch as batch
from tools import rtl_explore as explore


class ExploreTests(unittest.TestCase):
    def test_prefix_profit_and_schedule(self):
        streams = [
            ["01", "02", "03", "04"],
            ["01", "02", "03", "05", "06"],
            ["01+1", "02", "03", "04"],
        ]
        self.assertEqual(batch.groups(streams, False), [(3, [0, 1]), (0, [2])])
        self.assertEqual(
            batch.groups([["01", "02"], ["01", "03"]], False), [(0, [0]), (0, [1])]
        )
        self.assertEqual(
            batch.groups(
                [["01", "02"], ["01", "03"]], False, [[10, 41000], [10, 41000]]
            ),
            [(1, [0, 1])],
        )
        with self.assertRaisesRegex(ValueError, "schedule"):
            batch.execute(streams, 3, False, 4)
        with self.assertRaisesRegex(ValueError, "schedule"):
            batch.execute(streams[:2], 4, False, 4)

    def test_deep_groups_and_repeated_inputs(self):
        keys = [["01"] * 8 + ["02"]] * 4 + [["01"] + ["02"] * 8] * 4
        self.assertEqual(
            batch.groups(keys, True), [(8, list(range(4))), (8, list(range(4, 8)))]
        )

    def test_branch_priority_and_no_double_count(self):
        base = {"p7 branch 1234 skipped", "trainer branch 1234 taken"}
        goal = "p7 branch 1234 taken"
        self.assertEqual(explore.missing(base), {goal, "trainer branch 1234 skipped"})

        def row(name):
            return {"name": name, "contacts": ["01"], "image": "p7"}

        pool = [
            (row("a"), {"p7 retire 0123", "p7 retire 0124"}),
            (row("b"), {goal}),
            (row("c"), {goal}),
        ]
        picked = explore.choose(pool, base, 3)
        self.assertEqual([r["name"] for r in picked], ["b", "a"])
        self.assertEqual(picked, explore.choose(pool[::-1], base, 3))

    def test_repeatable_feedback_and_expansion(self):
        args = SimpleNamespace(seed=1256, count=32, extended=True)
        corpus = [{"name": "witness", "contacts": ["01", "02"], "image": "trainer"}]
        seeds = [("trainer", "seed", ["00", "01"]), ("p7", "manual", ["01", "02"])]
        with patch.object(explore, "seeds", return_value=seeds):
            first = list(explore.generate(args, 1, corpus))
            self.assertEqual(first, list(explore.generate(args, 1, corpus)))
            self.assertNotEqual(first, list(explore.generate(args, 2, corpus)))
        self.assertTrue(any("witness" in r["parents"] for r in first))
        self.assertEqual(
            {(r["image"], r["ram"]) for r in first},
            {(rom, ram) for rom in explore.IMAGES for ram in (4, 8)},
        )

    def test_divergence_is_fatal(self):
        row = {"name": "t", "image": "trainer", "ram": 4, "contacts": ["01"]}
        ref = (
            b"ok",
            {"retire 0001"},
            101,
            "wait 0f10 after 1 retirements and 101 steps",
        )
        pool = SimpleNamespace(map=map)
        with (
            patch.object(explore, "chip", return_value=ref),
            patch.object(batch, "execute", return_value=([(b"bad", *ref[1:])], {})),
            self.assertRaisesRegex(ValueError, "packed mismatch"),
        ):
            explore.confirm([row], pool)
        with (
            patch.object(explore, "chip", return_value="unresolved digit"),
            patch.object(batch, "execute") as run,
        ):
            self.assertEqual(explore.confirm([row], pool)[0], ["unresolved digit"])
            run.assert_not_called()
