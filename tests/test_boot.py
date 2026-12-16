import csv
import unittest

from tools.capture import compare
from tools.firmware import advance, walk
from tools.netlist import generate


class BootTests(unittest.TestCase):
    def test_variant_inputs(self):
        with open('docs/pins.csv') as f:
            rows = list(csv.DictReader(f))
        for variant in '12':
            pins, _ = generate(rows, variant)
            self.assertEqual(pins['P6', 'D4', 14], 'ground')
            self.assertEqual(pins['P6', 'D7', 15], 'absent')
            self.assertEqual(pins['P5', 'D27', 3], 'k1_n')
            with self.assertRaises(ValueError):
                generate(rows + [rows[0]], variant)
            with self.assertRaises(ValueError):
                generate([r for r in rows if r['part'] != 'D20'], variant)
            with self.assertRaises(ValueError):
                generate(rows[:-1], variant)

    def test_page_and_return(self):
        self.assertEqual(advance(0x7fff), 0x7f00)
        rom = bytearray(32768)
        rom[0x4000:0x4003] = bytes([0x31, 2, 0x55])
        table = {0x4000: ('page', 1), 0x4001: ('pv', 2),
                 0x6255: ('return', 1), 0x4003: ('return', 1)}
        starts, args, arcs, counts = walk(rom, table, 0x4000)
        self.assertEqual(starts, set(table))
        self.assertEqual(args, {0x4002})
        self.assertIn((0x6255, 'return', 0x4003), arcs)
        self.assertEqual(counts['empty_return'], 1)

    def test_overlap(self):
        rom = bytes([0x2c, 1])
        table = [('conditional', 2), ('m2', None), ('m2', None)]
        self.assertEqual(walk(rom, table, 0)[3]['conflicts'], 1)

    def test_capture_prefix(self):
        sample = dict(capture='0000', op='f0', access='')
        answer = dict(capture='', op='', access='R004L')
        traces = {'short': [sample], 'match': [sample, answer],
                  'other': [sample, dict(answer, access='R00cL')]}
        self.assertEqual(list(compare([sample, answer], traces)),
                         [('match', 2, 'consistent prefix'), ('other', 1, 'mismatch at row 2'),
                          ('short', 1, 'model stopped')])
        with self.assertRaises(ValueError):
            list(compare([dict(answer, access='xxxx')], traces))
