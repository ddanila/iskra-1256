"""The 125 speed test must keep giving the result printed in its manual."""

import subprocess
import unittest

from tools.console import command, encode
from tools.credits import listing
from tools.functional import ROOT


def session(text):
    keys = b"".join(encode(line) for line in text.splitlines())
    return subprocess.run(
        command(), input=keys, capture_output=True, timeout=10, check=True
    ).stdout


class SpeedTest(unittest.TestCase):
    def test_printed_result(self):
        folder = ROOT / "examples/iskra125"
        for name, value in [
            ("speed-test", b" 0.00609833451\n\r"),
            ("speed-test-literal", b" 0.006098334\n\r"),
        ]:
            with self.subTest(name=name):
                self.assertIn(value, session(listing(folder / f"{name}.txt")))


if __name__ == "__main__":
    unittest.main()
