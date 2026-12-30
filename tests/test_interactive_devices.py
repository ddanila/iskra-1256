"""Converters, the printer and the crane of 1985, typed, compiled and in П7."""

import unittest
from pathlib import Path

from tools.console import display
from tools.interactive.corpus import firmware
from tools.interactive.machines import recompiled, compiled, screen, typed
from tools.interactive.observer import run
from tools.interactive.ports import p7_keys, program
from tools.interactive.release import ATTACHED, DEVICES, LONG, replay
from tools.interactive.rom.machine import contacts, session

SCIENCE = Path("examples/fast/science")
PRINTER = dict(ISKRA_PRINTER="1")
MACHINES = (typed, compiled, recompiled)


def p7(lines, devices=None):
    """What a П7 program shows, prints on paper and sends to device 36."""
    keys = p7_keys([*("#" + r for r in lines), "СЧЕТ"])
    _, _, events = run((*firmware(), {}), bytes(4096), keys, True, devices=devices)
    return display(bytes(c for c, _ in events["D"])).split("CЧET")[-1], events


def paper(events):
    return bytes(c for c, _ in events["W"])


class Devices(unittest.TestCase):
    def test_converters(self):
        """The bytes of the converter are the same in П7."""
        read = (
            "word a = device(32, 11, 0)\nwait 1\na = device(32, 12, 0)\n"
            'print a, " ", device(32, 14, 0) mod 256'
        )
        rows = "32=>И12 11=>И14 0=>И13 F07 12=>И14 F08 И13=>И04 14=>И14 F08"
        for millivolts in (300, -300, 0, 77):
            devices = dict(ISKRA_ANALOG=str(millivolts))
            first = 128 * (millivolts < 0) + abs(millivolts) // 256
            want = [str(first), str(abs(millivolts) % 256)]
            shown = p7([*rows.split(), "ПЕЧАТЬ(И04,И13,)"], devices)[0]
            self.assertEqual(shown.split()[:2], want)
            for machine in MACHINES:
                shown = screen(machine(read, devices=devices)[1]).split()
                self.assertEqual(shown, [str(512 + first), want[1]])

    def test_a_motor(self):
        text = (SCIENCE / "drive.fi").read_text()
        devices = dict(ISKRA_ANALOG="drive")
        for target in (300, -120):
            for machine in MACHINES:
                keys = bytes(contacts(f"{target}\n"))
                _, events, _ = machine(text, keys, devices=devices)
                self.assertEqual(screen(events).split(), [str(target)] * 2)
                self.assertEqual([v for _, v, _ in events["A"]][-1], 0)
                self.assertLessEqual(max(abs(v) for _, v, _ in events["A"]), 200)

    def test_the_crane(self):
        """Each position of the lever gives the outputs of the listing."""
        text = (SCIENCE / "crane.fi").read_text()
        # П7 cannot write to the converter, so stop there and show the cells instead.
        lines = [r.removeprefix("#") for r in program("crane")[2:54]]
        cells = [f"{i + 10}=>И0{i}" for i in range(6)]
        show = "ПЕЧАТЬ(" + ",".join(f"СА1{i}" for i in range(6)) + ",)"
        seen = set()
        for lever in range(1, 7):
            inputs = [f'"{int(i == lever)}"=>СА0{i}' for i in range(7)]
            want = "".join(p7([*inputs, *cells, *lines, show])[0].split())[:6]
            seen.add(want)
            # At first nobody touches the lever.
            devices = "0" * 7 + "".join(str(int(i == lever)) for i in range(7))
            for machine in MACHINES:
                events = machine(text, devices=dict(ISKRA_CONTROLLER=devices))[1]
                sent = events["O"]
                self.assertEqual([c for c, _, _ in sent], [8, 9, 9, 9, 9, 9, 10])
                self.assertEqual(bytes(v for _, v, _ in sent), want.encode() + b"\0")
        self.assertGreater(len(seen), 3)

    def test_paper(self):
        """П7 sends the same characters. It ends a line the other way round."""
        text = 'word a = 12\noutput 12\nprint "ABЖЯ", a : 4\noutput 5\nprint a : 4'
        lines = ["12=>А01", "СЕЛЕКТ(3,12,100)", 'ПЕЧАТЬ("ABЖЯ",А01(3.0),)']
        lines += ["СЕЛЕКТ(3,5,64)", "ПЕЧАТЬ(А01(3.0),)"]
        for busy in ("0,0,0", "0,3,0"):
            devices = PRINTER | dict(ISKRA_DARO=busy)
            printed = paper(p7(lines, devices)[1])
            self.assertEqual(printed, b"AB\xf6\xf1  12\n\r")
            for machine in MACHINES:
                _, events, _ = machine(text, devices=devices)
                self.assertEqual(paper(events), printed[:-2] + b"\r\n")
                self.assertEqual(screen(events), "  12\r\n")

    def test_everything_that_is_shown_goes_to_paper(self):
        text = (
            "byte t[3]\nword n\noutput 12\ninput n\nt[0 : 3] = n\nat 1, 2\nput t[0 : 3], 33\n"
            "write -n{}\noutput 5\noutput 12\nprint n"
        )
        keys = bytes(contacts("42\n"))
        # The compiler on the Iskra has no fractions.
        for more, machines in ((", 1.5 : 5.2", MACHINES[:2]), ("", MACHINES)):
            sheets = [m(text.format(more), keys, devices=PRINTER) for m in machines]
            first, *others = [paper(events) for _, events, _ in sheets]
            self.assertIn(b" 42!-42", first)
            self.assertEqual(others, [first] * len(others))
            self.assertEqual({screen(events) for _, events, _ in sheets}, {""})

    def test_missing_devices(self):
        """П7 stops with error 43 or, for a printer without paper, with 44."""
        empty = PRINTER | dict(ISKRA_DARO="0,0,1")
        select = "СЕЛЕКТ(3,12,100)"
        for lines, text, devices, error in (
            (["32=>И12", "4=>И14", "F08"], "a = device(32, 4, 0)", {}, 43),
            ([select, 'ПЕЧАТЬ("A",)'], 'output 12\nput "A"', {}, 43),
            ([select, 'ПЕЧАТЬ("A",)'], 'output 12\nput "A"', empty, 44),
        ):
            with self.subTest(text, devices=devices):
                self.assertIn(f"OШИБKA {error}", p7(lines, devices)[0])
                text = "word a\n" + text
                last = screen(typed(text, devices=devices)[1]).split()
                self.assertEqual(last, ["?14", str(text.count("\n"))])
                with self.assertRaisesRegex(ValueError, "arithmetic fault"):
                    compiled(text, devices=devices)

    def test_errors_and_the_listing(self):
        def shown(text, devices=PRINTER):
            return session(text, devices=devices)[0].split("\r\n")[:-1]

        for text in (
            "print device(1)",
            "print device(1, 2)",
            "print device(1, 2, 3, 4)",
            "print device 1, 2, 3",
            "print random(1, 2)",
            "print (1, 2)",
            "output",
            "output 1, 2",
        ):
            with self.subTest(text):
                self.assertRegex(shown(text + "\n")[0], r"^\?1 1$")
        # A stop or an error returns to the display.
        self.assertEqual(shown("output 12\nprint 5\nprint 1 / 0\n<RUN>")[-1], "?11 3")
        self.assertEqual(shown("output 12\nprint 5\n<RUN>\n= 6\n")[-1], "6")
        text = "WORD A = 2 * DEVICE(36, (4 + 1), -A) + 1"
        self.assertEqual(shown(text + "\n<LIST>"), ["  1 " + text])
        # The compiler on the Iskra needs no call of DEVICE behind its first argument.
        analog = dict(ISKRA_ANALOG="0")
        text = "print 1 + device(36, 4 * (3 - 2), {}) / 256 * 5, device(36, 4, 0)"
        for last, machines in (("device(36, 4, 9)", MACHINES[:2]), ("9", MACHINES)):
            for machine in machines:
                events = machine(text.format(last), devices=analog)[1]
                self.assertEqual(screen(events).split(), ["11512"])

    def test_circuit(self):
        self.assertGreater(replay(DEVICES, LONG, devices=ATTACHED), 0)


if __name__ == "__main__":
    unittest.main()
