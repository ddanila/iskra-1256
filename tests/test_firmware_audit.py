import json
import unittest
from unittest.mock import patch

from tools.firmware_audit import Map, findings, validate_message
from tools.firmware_search import CORPUS, generate, profile, trap


class AuditTest(unittest.TestCase):
    def test_overlap_and_page_wrap(self):
        m = Map(bytes(16384))
        with patch("tools.firmware_audit.isa", return_value={0: {"size": 2}}):
            m.add(
                {"id": "first", "retired": 3},
                {("P", 0x12FF): 3, ("T", 7, 0x1200, 0): 2},
            )
            m.add({"id": "second", "retired": 1}, {("P", 0x1200): 1})
        self.assertEqual(m.roles[0x1200], 7)
        self.assertEqual(m.witness[0x1200], {1: 1, 2: 0, 4: 0})
        self.assertEqual(m.roles[0x1300], 0)
        self.assertEqual(m.hits[0x12FF], 3)
        self.assertIn("multiple roles", findings("operand", 7))
        self.assertIn("executed text", findings("text", 1))
        self.assertIn("read as data only", findings("instruction", 4))
        self.assertNotIn("executed raw", findings("raw", 0))

    def test_message(self):
        run = trap(1, "1")
        self.assertEqual(
            run["contacts"], json.loads(CORPUS.read_text())["p7"][0]["contacts"]
        )
        _, events = profile(run)
        validate_message(events)
        del events["E", 0x182E, 0x1A3A]
        with self.assertRaises(ValueError):
            validate_message(events)

    def test_seed(self):
        for image in ["p7", "trainer"]:
            self.assertEqual(
                list(generate(image, 1256, 12)), list(generate(image, 1256, 12))
            )
