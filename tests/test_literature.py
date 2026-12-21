"""Offline controls for the historical source comparisons."""
import binascii
import unittest

from tools.basic_identify import decode, listing, unpack


def record(b):
    b = b.ljust(256, b'\x00')
    return b + (binascii.crc_hqx(b, 65535) ^ 65535).to_bytes(2, 'big') + b'\xff'*3


class Cassette(unittest.TestCase):
    def test_links(self):
        h = record(bytes.fromhex("a5 7465737420202020 80 0c00 6000 1e08"))
        body = bytes.fromhex("2708 6400 a0 20 0f28 00 0000 01")
        result = decode(h, record(body))
        self.assertEqual(result['lines'][0]['text'], "WIDTH 40")
        self.assertEqual(result['remainder'], '000001')
        self.assertTrue(decode(h, body[:6])['partial'])
        for bad in (b'\x20'+body[1:], body[:-3]+b'123'):
            with self.assertRaises(ValueError):
                decode(h, record(bad))
        with self.assertRaises(ValueError):
            unpack(h[:3]+b'!'+h[4:])

    def test_context(self):
        self.assertEqual(''.join(listing(b'\xc9 \xdd:\x91"\xc9":\x8f\xd9\xb0')), 'KEY OFF:PRINT"Щ":REM\'А')
        with self.assertRaises(ValueError):
            list(listing(b'\x1c\x00'))
