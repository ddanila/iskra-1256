"""Offline checks for the museum evidence and its commissioning scopes."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import supplement
from tools.adoption_report import matrix


class Supplement(unittest.TestCase):
    def test_out_of_order_ranges(self):
        with tempfile.TemporaryDirectory() as folder:
            index = Path(folder) / "index.json"
            with patch.object(supplement, "INDEX", index):
                for sections in (
                    [[1, "context", "one"]],
                    [[2, "new", "two"], [2, "new", "duplicate"]],
                ):
                    index.write_text(
                        json.dumps([dict(id=1, pages=2, sections=sections)])
                    )
                    with self.assertRaises(ValueError):
                        supplement.inventory()

    def test_changed_scan_is_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "531.pdf"
            path.write_bytes(b"other edition")
            with patch.object(supplement, "OUT", path.parent):
                with self.assertRaisesRegex(ValueError, "differs from reviewed"):
                    supplement.acquire(dict(id=531, file="a.pdf", sha256="0" * 64))
            self.assertEqual(path.read_bytes(), b"other edition")

    def test_installations(self):
        configurations = matrix()
        for section, expected in (("7.8", {"6"}), ("7.9", {"5", "6", "7"})):
            self.assertEqual(
                {
                    k
                    for k, items in configurations.items()
                    if any(item["section"] == section for item in items)
                },
                expected,
            )
        pages = supplement.inventory()
        self.assertIn(
            "П12", next(r["title"] for r in pages if r["id"] == 932 and r["page"] == 14)
        )
