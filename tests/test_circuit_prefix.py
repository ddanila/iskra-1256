import unittest

from tools.circuit import check_prefix


class KnownBits(unittest.TestCase):
    def test_unknown_ram_completion(self):
        edge = "R 2c7 24 2c9 ff 0 1 1 ff 0 0 1 2 10d 8a 0 0 0 0 0 c5 3:8a:0:ff:0"
        concrete = "R 2c7 24 2c9 80 ff 1 1 0 ff 0 1 2 10d 8a 0 0 0 0 0 0 3:8a:80:ff:ff"
        check_prefix(edge, concrete)
        for wrong in (
            edge.replace("ff 0 1", "ff 1 1"),
            edge.replace("0:ff:0", "0:ff:80"),
            edge.replace("3:8a", "3:8b"),
            edge.replace("2c9", "2ca"),
            edge.replace("1 1 ff", "1 2 ff"),
        ):
            with self.assertRaises(AssertionError):
                check_prefix(wrong, concrete)
