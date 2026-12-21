import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from tools import ram64


class WorkspaceLimit(unittest.TestCase):
    def test_photo_history(self):
        ram64.photo(48)
        ram64.photo(64)
        ram64.photo(64, ("СБРОС",))
        ram64.photo(64, ("СЧЕТ",))
        ram64.photo(64, ("#1=>А00", "СБРОС"))

    def test_empty_run_clears_variables(self):
        run = ram64.session(64, ("1=>А01", "СЧЕТ", "А01=>А02"))
        ram64.check(run, ["= 1.0000000", "= 0.0000000"])

    def test_expression_guard(self):
        _, image, mask = ram64.console.command()
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "journey"
            for kib, cold, scanned in [(48, "C000", "BFDF"), (64, "0000", "FFDF")]:
                for prefix, expected in [((), cold), (("СЧЕТ",), scanned)]:
                    with self.subTest(kib=kib, prefix=prefix):
                        run = ram64.session(kib, (*prefix, ram64.PROBE), ISKRA_JOURNEY=str(path))
                        ram64.check(run, [ram64.ERROR if expected == "0000" else "= 7.0000000"])
                        events = ram64.checkpoints(path, run, image.read_bytes(), mask.read_bytes())
                        self.assertEqual(ram64.guard(events, kib, bool(prefix)), expected)
