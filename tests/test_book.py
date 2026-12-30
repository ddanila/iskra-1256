"""Printed results must come from the answer, never from an echoed command."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import book


class BookTests(unittest.TestCase):
    def test_card(self):
        html = book.sheet(book.BOOK / "card.md", {}, 1)
        self.assertIn('class="card"', html)
        self.assertIn("<td>выражение =&gt; А00</td>", html)
        self.assertIn("<footer>", html)
        self.assertNotIn("|---", html)

    def test_inventory(self):
        rules = book.inventory()
        self.assertEqual(rules["err25"]["scan"], "73")
        self.assertEqual(rules["err52"]["scan"], "74")
        self.assertNotIn("err24", rules)

    def test_replay(self):
        transcript = ":1/0=>A00\r\n\tOШИБKA 25\r\n:7*8=>A00\r\n= 56.000000\r\n:"
        record = {"result": ["ОШИБКА 25", "= 56.000000"]}
        book.compare("trial", record, transcript)
        for bad in [
            transcript[:-1],
            transcript.replace("25", "26"),
            transcript.replace("56.", "57."),
        ]:
            with self.assertRaises(ValueError):
                book.compare("trial", record, bad)

    def test_whitespace_and_exponent(self):
        self.assertEqual(
            book.outputs(":CЧET \r\n   * \n\r 1.0737418E+09\n\r:"),
            ["   *", " 1.0737418E+09"],
        )
        with self.assertRaises(ValueError):
            book.compare("trial", {"result": ["1.0000000"]}, ":1.0000000\r\n:")

    def test_keyboard_replies(self):
        transcript = ":CЧET \r\n?3\r\n?4\r\n 5.0000000\n\r:"
        record = {"result": ["?3", "?4", " 5.0000000"]}
        book.compare("trial", record, transcript)
        with self.assertRaises(ValueError):
            book.compare("trial", record, transcript.replace("?4", "4"))

    def test_exercise_links(self):
        record = {"lines": ["№ Н=>А00"], "credit": "test", "result": ["?3"]}
        html = book.example("trial", record)
        self.assertIn("#workbench", html)
        self.assertIn("№ Н=&gt;А00", html)
        self.assertIn('aria-controls="answer-trial"', html)
        self.assertIn('id="answer-trial"', html)
        manual = book.example("trial", dict(record, scan=53))
        self.assertIn("?program=trial", manual)
        self.assertNotIn("#workbench", manual)

    def test_edited_translation(self):
        with (
            TemporaryDirectory() as d,
            patch.object(book, "OUT", Path(d)),
            patch.object(book, "BOOK", Path(d)),
        ):
            page = Path(d) / "lesson.md"
            page.write_text("# Пример\n\n<!-- example: demo -->\n")
            target = Path(d) / "en" / page.name
            target.parent.mkdir()
            digest = book.hashlib.sha256(page.read_bytes()).hexdigest()
            target.write_text(
                f"<!-- source-sha256: {digest} -->\n# Example\n\n<!-- example: demo -->\n"
            )
            book.translations([page])
            target.write_text(target.read_text().replace("demo", "different"))
            with self.assertRaises(ValueError):
                book.translations([page])

    def test_chapter_order(self):
        with TemporaryDirectory() as d:
            first, next_page = Path(d) / "first.md", Path(d) / "more.md"
            first.write_text("# 1. Начало")
            next_page.write_text("# 2. Продолжение")
            self.assertEqual(book.chapters([first, next_page]), {"first": 1, "more": 2})
            with self.assertRaises(ValueError):
                book.chapters([next_page, first])

    def test_grouped_rules(self):
        entries = book.reference_entries([Path("ref-jump.md"), Path("ref-loop.md")])
        self.assertEqual(entries["equal"], entries["jump"])
        self.assertEqual(entries["end-loop"], entries["loop"])

    def test_timed_stop(self):
        record = {
            "lines": ["СЧЕТ ~30"],
            "credit": "test",
            "result": ["ОСТАНОВ"],
            "scan": 52,
        }
        html = book.example("trial", record)
        self.assertNotIn("~30", html)
        self.assertNotIn('class="copy"', html)
        self.assertIn("?program=trial", html)
