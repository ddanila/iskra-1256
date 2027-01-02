"""Every program says who made it and when."""

import json
from pathlib import Path
import unittest

from tools import credits
from tools.console import encode


class Credits(unittest.TestCase):
    def test_every_file_carries_its_notice(self):
        for name in credits.files():
            with self.subTest(name):
                text = (credits.ROOT / name).read_text()
                self.assertEqual(credits.stamp(name, text), text, "run make credits")

    def test_notice_tells_period_work_from_modern(self):
        self.assertIn("© LLM, Danila Sukharev, 2026. Modern", credits.credit("software/chess.txt").notice)
        life = credits.credit("software/life.txt").notice
        self.assertTrue(life.startswith("© Е. Шушарина, 1989. Period work"), life)

    def test_magazine_export(self):
        from tools.ino import lessons
        from tools.literature_run import contacts

        programs = list(lessons())
        keys = [p["id"].removeprefix("history-") for p in programs]
        self.assertCountEqual(
            keys,
            [p.stem for p in (credits.ROOT / "examples/ino").glob("*.txt")] + ["minimum-equal"],
        )
        for item in programs:
            key = item["id"].removeprefix("history-")
            with self.subTest(key):
                kind = "modern" if key in {"kasmon", "ukhta", "inpo"} else "adapted"
                self.assertEqual(item["kind"], kind)
                self.assertIn("LLM, Danila Sukharev, 2027", item["credit"])
                journal = ("Микропроцессорные средства и системы" if key == "lottery"
                           else "Информатика и образование")
                self.assertIn(journal, item["credit"])
                self.assertIn("Modern program" if kind == "modern" else "Period work", item["credit"])
                lines = ["; " + item["credit"], *item["lines"]]
                self.assertEqual(contacts(lines + item.get("inputs", [])), item["contacts"])

    def test_notice_is_never_typed(self):
        path = credits.ROOT / "software/calibration.txt"
        self.assertNotEqual(path.read_text(), credits.listing(path))
        self.assertEqual(encode(path.read_text().splitlines()[0]), b"")
        self.assertNotEqual(encode("; 1"), b"")

    def test_modern_games_and_films_show_the_credit(self):
        from tools.distribution import PLAYS

        for name in [*PLAYS, "eclipse", "journey", "video", "night", "motion"]:
            with self.subTest(name):
                self.assertIn(credits.SCREEN, credits.listing(credits.ROOT / f"software/{name}.txt"))

    def test_catalog_credits_every_program(self):
        path = Path("build/workloads.json")
        if not path.is_file():
            self.skipTest("make workload-catalog")
        data = json.loads(path.read_text())
        for item in [*data["programs"], *data["trainer"]["programs"]]:
            self.assertIn("©", item["credit"], item["id"])


if __name__ == "__main__":
    unittest.main()
