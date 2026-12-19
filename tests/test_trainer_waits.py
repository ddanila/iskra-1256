"""Cassette copies and independent return controls for keyboard input."""

import unittest
from unittest.mock import patch

from tools import trainer_block, trainer_waits
from tools.reading_cases import runs


class KeyboardWaits(unittest.TestCase):
    def test_only_one_payload_bit_changes(self):
        items = {r["id"]: r for r in runs("trainer") if r["id"].startswith("p12-wait-")}
        block = bytes(range(256)) * 15 + bytes(range(248)) + bytes([0x60])
        with patch.object(trainer_block, "record", return_value=block):
            for case in ("cold", "reject", "bound", "run"):
                intact = items[f"p12-wait-valid-{case}"]
                fault = items[f"p12-wait-{case}"]
                self.assertEqual(intact["contacts"], fault["contacts"])
                self.assertEqual(
                    intact["p12"],
                    {k: v for k, v in fault["p12"].items() if k != "flipBit"},
                )
                changed = trainer_block.input_block(fault)
                self.assertEqual(trainer_block.input_block(intact), block)
                self.assertEqual(
                    [
                        (i, x ^ y)
                        for i, (x, y) in enumerate(zip(block, changed, strict=True))
                        if x != y
                    ],
                    [(trainer_block.ADDRESSES.index(49), 1)],
                )
            self.assertEqual(
                trainer_block.input_block(items["p12-wait-sum"]),
                block[:-1] + bytes([0x61]),
            )

    def test_payload_fault_cannot_also_change_checksum(self):
        base = {"id": "bit", "image": "trainer"}
        cfg = {"loadFrom": "p12-record-algol", "flipBit": {"offset": 41, "bit": 0}}
        trainer_block.settings(dict(base, p12=cfg))
        for bad in (
            {"badChecksum": True},
            {"flipBit": {"offset": -1, "bit": 0}},
            {"flipBit": {"offset": 4088, "bit": 0}},
            {"flipBit": {"offset": 0, "bit": 8}},
            {"flipBit": {"offset": 0, "bit": False}},
            {"flipBit": None},
        ):
            with self.assertRaises(ValueError):
                trainer_block.settings(dict(base, p12=cfg | bad))

    def test_field_contacts_form_complete_pairs(self):
        seen = set()
        for item in trainer_waits.cases():
            last = int(item["contacts"][-1], 16)
            pair = (item["id"].split("-")[1], last)
            self.assertNotIn(pair, seen)
            seen.add(pair)
        self.assertEqual(
            seen,
            {
                (field, register + key)
                for field in ("algol", "fortran", "boolean")
                for register in (0, 128)
                for key in range(107)
            },
        )
