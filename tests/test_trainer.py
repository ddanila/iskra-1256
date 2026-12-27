"""Upper ROM pair, 4 KiB, physical contacts in and display bytes out."""
import unittest

from tools.credits import listing
from tools.trainer import EXAMPLES, contacts, prepare, replay


class Trainer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prepare()

    def execute(self, name, data=""):
        source = listing(EXAMPLES / (name + ".txt")).rstrip()
        out = replay(source + "$$<DISPLAY>" + data)
        self.assertNotIn(b"ERROR", out)
        self.assertNotIn(b"BUST", out)
        self.assertEqual(out.count(b"!0003 RUN"), 1)
        self.assertTrue(out.endswith(b"!0017 STOP\r\n"), out[-120:])
        return out.split(b"!0003 RUN")[1].split(b"!0017 STOP")[0]

    def test_keys_and_translation(self):
        self.assertEqual(list(contacts("END$$<DISPLAY>")), [0x64, 0x94, 0x94, 0x53])
        with self.assertRaises(ValueError):
            list(contacts("π"))
        self.assertIn(b"!0016 BUST", replay("PROGRAM\nSTOP\nEND<RUN>"))
        self.assertIn(b"45756.0", self.execute("product"))
        self.execute("assignment")

    def test_primary_letters_and_shifted_keys(self):
        layout = "ЙЦУКЕНГШЩЗХФЫВАПРОЛДЖЭЧСМИТЬБЮЯ"
        self.assertEqual(list(contacts(layout)), list(range(0x2C, 0x4B)))
        self.assertEqual(list(contacts("ЪХXЙJУU")), [0x20, 0x36, 0xC7, 0x2C, 0xAC, 0x2E, 0xAE])
        self.assertEqual(list(contacts("ВВОД(ВЫВОД(")), [0xD9, 0xD8])
        self.assertEqual(list(contacts("'ВВОД('")), [0x97, 0x39, 0x39, 0x3D, 0x3F, 0x2A, 0x97])
        out = replay("BEGIN\nВЫВОД('ЪХXЙJУU')\nEND$$<DISPLAY>")
        self.assertIn(b"\r\n_XX\xeaJ\xf5U\r\n!0017 STOP", out)

    def fit(self, number, readings, expected):
        out = self.execute("calibration" + str(number), "4 1 2 3 4 " + readings + "\n")
        report = out.split(b"YA(2)=")[-1].split(b"\r\n", 1)[1]
        self.assertEqual([float(field) for field in report.split()], expected)

    def test_significant_intercept(self):
        self.fit(1, "12 14 17 18 2 14 16", [190.477, 18.51, 10, 2.1, 2.381, 1.0511])

    def test_through_origin(self):
        data = "2 4 6 9 2 4 6"
        self.fit(1, data, [1.1133, 18.51])
        self.fit(2, data, [1.1133, 18.51, 2.1333, 2.3438, 0.486])

    def test_program_two_twelfth_point(self):
        data = "12 1 2 3 4 5 6 7 8 9 10 11 12 2 4 6 9 10 12 14 16 18 20 22 24 2 4 6 "
        source = listing(EXAMPLES / "calibration2.txt").rstrip()
        printed = source.replace("TS(11)=", "TS(10)=").replace(",2.23,2.20", ",2.23")
        self.assertIn(b"!0105 ERROR", replay(printed + "$$<DISPLAY>" + data))
        self.assertIn(b"2.4923    0.2336", self.execute("calibration2", data))

    def test_algol_loop_and_io(self):
        self.assertIn(b"A=55.0000", self.execute("sum"))
        self.assertIn(b"A=42.0000", self.execute("double", "21 "))

    def test_heat_transfer(self):
        data = (EXAMPLES / "boiler.in").read_text().split()
        report = self.execute("boiler", " ".join(data) + " ")
        self.assertRegex(report, rb"K=\s+861\.6 F=\s+48\.5")
        data[12] = "1000"  # Exercise the separate warning path.
        self.assertIn(b"FILM BOILING", self.execute("boiler", " ".join(data) + " "))

    def test_dryer(self):
        data = (EXAMPLES / "dryer.in").read_text().strip()
        report = self.execute("dryer", data + " ")
        # Printed p. 460 rounds these to 9.927, 12.41, 1668 and 17.95.
        self.assertRegex(report, rb"9\.9271\s+12\.4089\s+1668\.0100\s+17\.9462")
