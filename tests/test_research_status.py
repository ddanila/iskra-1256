import unittest
from tools.research_status import REGISTER, parse


class Register(unittest.TestCase):
    def test_existing_register(self):
        rows = parse(REGISTER.read_text().replace("\n  ", " "))
        self.assertEqual(rows["E22"]["status"], "physical")
        self.assertIn("19", rows)
        self.assertNotIn("resolved", {row["status"] for row in rows.values()})

    def test_invalid_records(self):
        row = "| 1 | Question | Test | local |"
        for text in [
            row + "\n" + row,
            row.replace("local", "resolved"),
            row.replace("local", "unknown"),
            row.replace("Test", "[bad](absent.md)"),
        ]:
            with self.assertRaises(ValueError):
                parse(text)
