"""Translated Iskra 125 programs give their printed results and match the tables."""

import re
import subprocess
import unittest

from tools.console import command, display, encode
from tools.credits import listing
from tools.functional import ROOT

FOLDER = ROOT / "examples/iskra125"
# The end of each run, without line breaks.
RESULTS = {
    "speed-test": "0.00609833451",
    "speed-test-literal": "0.006098334",
    "test-1": "865.304388719",
    "test-3": "26.9013542826",
    "test-3-input": "1.250",
    "manual-constants": "10.3073680752",
    "manual-input": "6.0000000",
    "manual-expression": "6.0000000",
    "manual-jump": "1.0000000",
    "manual-call": "1.0000000",
    "manual-condition": "0.0000000",
    "manual-dispatch": "1.0000000 2.0000000 3.0000000",
    "manual-triangle": "1.250 22.00 0.505 1.348",
    "manual-loop": "196.00000 198.00000 200.00000",
    "manual-quadratic": "3.0000000 2.0000000",
    "manual-quadratic-indexed": "3.0000000 2.0000000",
    "manual-factorial": " ".join(["120.00000"] * 5),
    "manual-timing": "1000.0000",
}
MANUAL = (
    "11.2000 20.0000 21.0000 -21.0000 -20.0000 20.0000 4.47214 4.00000 229.106 "
    "1169.63 20.4212 3.01657 0.15082 0.15198 0.15257 0.98838 0.77955 0.86094 "
    "1.39408 0.88406 2.42072"
)


def session(name):
    text = listing(FOLDER / f"{name}.txt")
    keys = b"".join(encode(line) for line in text.splitlines())
    result = subprocess.run(
        command(), input=keys, capture_output=True, timeout=10, check=True
    )
    return display(result.stdout)


class Programs(unittest.TestCase):
    def test_results(self):
        for name, value in RESULTS.items():
            with self.subTest(name=name):
                output = " ".join(session(name).split())
                self.assertNotIn("ШИБ", output)
                self.assertTrue(output.endswith(f" {value} :"), output[-200:])

    def test_manual_calculation(self):
        shown = re.findall(r"^= ?(\S+)", session("test-2"), re.M)
        self.assertEqual(" ".join(shown), MANUAL)

    def test_tables_match_listings(self):
        for page in ("iskra125-programs.md", "iskra125-programs-ru.md"):
            text = (ROOT / "docs" / page).read_text()
            found = set()
            for section in text.split("\n## ")[1:]:
                link = re.search(r"examples/iskra125/([\w-]+)\.txt", section)
                if not link:
                    continue
                name = link[1]
                found.add(name)
                table = section.split("|---|---|---|\n")[1].split("\n\n")[0]
                cells = [row.split(" | ")[1] for row in table.splitlines()]
                shown = "".join(s for c in cells for s in re.findall(r"`([^`]+)`", c))
                lines = listing(FOLDER / f"{name}.txt").splitlines()
                program = [s[1:] for s in lines if s.startswith("#")] or lines
                with self.subTest(page=page, name=name):
                    self.assertEqual(shown, "".join(program))
            files = [*FOLDER.glob("test-*.txt"), *FOLDER.glob("manual-*.txt")]
            self.assertEqual({p.stem for p in files} - found, set())

    def test_full_listing(self):
        program = listing(FOLDER / "speed-test.txt")
        for page in ("iskra125.md", "iskra125-ru.md"):
            self.assertIn(program, (ROOT / "docs" / page).read_text())


if __name__ == "__main__":
    unittest.main()
