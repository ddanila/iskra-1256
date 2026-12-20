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

    def test_russian_reference(self):
        pub.ru.validate(pub.CHAPTERS)
        for row in entries():
            translated = pub.item(row, True)
            self.assertIn(f'id="{row["id"]}"', translated)
            self.assertIn(row["soviet"], translated)
            self.assertIn(row["example"] + " → " + row["hex"], translated)
            self.assertIn(row["result"], translated)
            self.assertIn(pub.ru.name(row), translated)
        for octal in (True, False):
            self.assertEqual(
                pub.grid(octal, russian=True).split('<div class="map">')[1],
                pub.grid(octal).split('<div class="map">')[1],
            )
        self.assertEqual(len(list(pub.russian_card())), 2)
        self.assertEqual([p[0] for p in pub.audit_pages()], [p[0] for p in pub.audit_pages(True)])
        with patch.object(pub.ru, "AUDIT", {}), self.assertRaises(ValueError):
            pub.ru.validate(pub.CHAPTERS)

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


class Audit(unittest.TestCase):
    def test_inventory(self):
        from tools.isa_audit import TAG, register

        result = register()
        self.assertEqual(len(result["codes"]), 256)
        self.assertEqual(len(result["entries"]), 44)
        self.assertEqual(result["codes"]["39"]["mate"], "31")
        self.assertEqual(result["codes"]["32"]["finding"], "GAPS")
        self.assertEqual(result["entries"]["OP-30"]["effects"]["highPage"], "HIGH")
        self.assertEqual(result["entries"]["OP-35"]["effects"]["EA"], "EA")
        self.assertEqual(result["entries"]["OP-3B"]["effects"]["unmatched"], "STALE")
        self.assertEqual(result["entries"]["OP-31"]["effects"]["W1"], "HOLD")
        self.assertEqual(result["entries"]["OP-98"]["effects"]["PAGE"], "RAM")
        self.assertEqual(result["entries"]["OP-3F"]["effects"]["W2"], "FREE")
        self.assertEqual(result["entries"]["OP-29"]["effects"]["wait"], "BUS")
        for path in ["README.md", "isa/README.md"]:
            self.assertIn(TAG, Path(path).read_text())

    def test_discriminators(self):
        from tools.isa_probes import bank_after, physical_page

        for pc in (0x1200, 0x3200):
            for old in (0, 1):
                self.assertEqual(bank_after(pc, old, False), old)
                first = bank_after(pc, old)
                second = bank_after(pc + 1, first)
                self.assertEqual(first, second)
                self.assertNotEqual(second, 1 - first)  # Toggle mutant
                self.assertEqual(first, int(pc < 0x2000))
        for page in range(256):
            result = physical_page(page, 42)
            self.assertEqual(result, ((page * 256 + 42) % 16384))
            if page >= 64:
                self.assertNotEqual(result, page * 256 + 42)  # Wide PC mutant

    def test_invalid_claims(self):
        from tools.isa_audit import FINDINGS, PROOFS, register

        with patch.dict(PROOFS, {"BANK": "missingProof"}), self.assertRaises(ValueError):
            register()
        with (
            patch.dict(
                FINDINGS, {"BANK": ("Schematic-derived", "traced", "broken", "x", "y", "isa-audit", "z")}
            ),
            self.assertRaises(ValueError),
        ):
            register()
