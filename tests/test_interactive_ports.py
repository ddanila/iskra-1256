"""Play each port as its П7 original is played."""

import unittest
from concurrent.futures import ThreadPoolExecutor

from tools.interactive.ports import PORTS, play


class Ports(unittest.TestCase):
    def test_same_pictures(self):
        # play() raises if a port shows anything other than the original does.
        with ThreadPoolExecutor(4) as pool:
            for port, rows in zip(PORTS, pool.map(play, PORTS), strict=True):
                with self.subTest(port.name):
                    self.assertLess(
                        rows["Interactive"]["bytes"], 3302, "too long for 4 KiB"
                    )


if __name__ == "__main__":
    unittest.main()
