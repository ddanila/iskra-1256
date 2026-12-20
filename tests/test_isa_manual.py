"""ISA publication invariants without importing a CPU or installing Lean."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import isa_publish as pub
from tools.isa_entries import entries
from tools.isa_manual import RULES


class Manual(unittest.TestCase):
    def test_examples(self):
        for row in entries():
            self.assertEqual(len(bytes.fromhex(row["hex"])), row["length"])
            self.assertIn(row["rule"], RULES)
            self.assertEqual(len(row["flags"].split()), 2)
            self.assertIn(int(row["hex"][:2], 16), pub.extent(row))
            self.assertTrue((pub.ISA / "lean/Iskra" / (pub.module(row) + ".lean")).exists())

    def test_radices(self):
        for octal in [True, False]:
            grid = pub.grid(octal)
            self.assertEqual(grid.count("<td "), 256)
            for op in range(256):
                self.assertEqual(grid.count(f'title="{op:02X}h · {op:03o}o"'), 1)
        self.assertEqual(len(list(pub.card())), 2)

    def test_translation(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source = root / "chapter.md"
            source.write_text("original")
            (root / "ru").mkdir()
            with (
                patch.object(pub, "ISA", root),
                patch.object(pub, "OUT", root),
                patch.object(pub, "CHAPTERS", [source]),
            ):
                item = pub.translations(False)["chapter"]
                self.assertEqual(item["status"], "missing")
                (root / "ru" / source.name).write_text(
                    f"<!-- source-sha256: {item['sha256']} -->\nПеревод"
                )
                self.assertEqual(pub.translations(False)["chapter"]["status"], "current")
                source.write_text("revision")
                with patch("builtins.print"):
                    self.assertEqual(pub.translations(False)["chapter"]["status"], "stale")
