"""Small traces isolate register masks from the size of the replay corpus."""

import unittest

from tools.firmware_evidence import track_calls


class FirmwareEvidence(unittest.TestCase):
    def test_partial_writes_restores_and_nested_calls(self):
        data = {"records": {"10": {}, "20": {}}}
        track_calls(
            [
                [0, 10, 1, 0, 0, 0, 1],
                [10, 11, 0, 0, 0, 1, 1, 1, 24, 15, 0, 3],
                [11, 20, 1, 0, 0, 1, 2],
                [20, 21, 0, 0, 0, 2, 2, 0, 24, 255, 3, 3, 1, 25, 255, 0, 1],
                [21, 13, 2, 0, 0, 2, 1],
                [13, 14, 0, 0, 0, 1, 1, 1, 24, 15, 3, 0],
                [14, 2, 2, 0, 0, 1, 0],
            ],
            data,
            "nested",
        )
        outer = data["records"]["10"]["registers"]
        self.assertEqual(outer["example"], ["nested", 1, 7])
        self.assertEqual(outer["masks"], {24: [240, 15, 0], 25: [0, 255, 1]})
        self.assertEqual(data["records"]["20"]["registers"]["masks"][24], [255, 0, 0])
        self.assertEqual(data["witness"]["20/24/R/255"], ["nested", 4])

    def test_page_wrap_and_unmatched_return(self):
        data = {"records": {"7": {}}}
        track_calls(
            [
                [0x1FE, 7, 1, 0, 0, 15, 0],
                [7, 0x100, 2, 0, 0, 0, 15],
                [0x100, 7, 1, 0, 0, 15, 0],
                [7, 0x200, 2, 0, 0, 0, 15],
            ],
            data,
            "wrap",
        )
        self.assertEqual(data["records"]["7"]["registers"]["calls"], 1)

    def test_missing_memory_and_table_witness(self):
        data = {"records": {}}
        track_calls(
            [
                [1, 2, 4, 0, 0, 0, 0, 0x7F, 17, 2, 24, 255, 0, 0],
                [2, 3, 0, 0, 0, 0, 0, 0, 280, 255, 0, 0],
            ],
            data,
            "tables",
        )
        self.assertEqual(data["witness"], {})
        self.assertEqual(data["tableWitness"], {"1/127": ["tables", 1]})
