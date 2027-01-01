"""Programs and arrays on cassette, with whole zones and on the timed drive."""

import hashlib
import random
import unittest
from concurrent.futures import ThreadPoolExecutor

from tools.fast.common import keyboard_source
from tools.interactive.examples import EXAMPLES, source
from tools.interactive.machines import (
    compiled,
    listed,
    native,
    recompiled,
    screen,
    typed,
)
from tools.interactive.observer import Cassette
from tools.interactive.release import GAMES, port
from tools.interactive.rom import codes, tape
from tools.interactive.rom.editor import FILL, FIRST, PAGES
from tools.interactive.rom.machine import after, contacts, session

MACHINES = (typed, compiled, recompiled)
SUM = "word x = 0\nfor i = 1 to 20\nx += i\nend\nprint x\n"
STOP = bytes([codes.COMMANDS["<STOP>"]])
# Two files, one with a Russian name, read back in part and by the next name.
DATA = """byte a[512]
byte b[20]
word i = 0
while i < 300
    a[i] = i and 127
    i += 1
end
b[0] = "HELLO"
save "FIRST", b[0 : 5]
save "ДАННЫЕ", a[0 : 300]
"""
BACK = """byte a[512]
byte b[5]
rewind
load "ДАННЫЕ", a[0 : 512]
print a[5], " ", a[299], " ", a[300]
rewind
load "", b[0 : 5]
put b[0 : 5], "*"
"""
SHOWN = "5 43 0\r\nHELLO*"
# It keeps the addresses of an array and of a procedure in its variables.
CALLS = """byte a[4]
word n
proc add(v)
n += v
a[2] = n
end
add(3)
add(4)
print a[2]
"""


def say(text, cassette):
    return session(text, tape=cassette)[0].split("\r\n")


def keys(text):
    return bytes(contacts(text))


def program(ram):
    """The chain, the names and the used part of each page."""
    parts = [ram[512:768]]
    for page in range(FIRST, PAGES):
        fill = ram[512 + FILL + page]
        if fill != 255:
            parts.append(ram[page * 256 : page * 256 + fill + 2])
    return parts


class Programs(unittest.TestCase):
    def test_every_program_returns(self):
        """What comes back from tape is what was saved, byte for byte."""

        def check(item):
            name, text = item
            lines = keyboard_source(text)[0]
            cassette = Cassette()
            _, saved, *_ = session(lines + 'save "IT"\n', tape=cassette)
            shown, loaded, *_ = session('load "IT"\n', tape=cassette)
            self.assertEqual(shown, "IT\r\nOK\r\n", name)
            self.assertEqual(program(loaded), program(saved), name)
            # The machine can go on editing what it loaded.
            after_, *_ = session('load "IT"\nprint 1\n<LIST>', tape=cassette)
            before, *_ = session(lines + "print 1\n<LIST>")
            self.assertEqual(after_, "IT\r\nOK\r\n" + before, name)

        programs = {n: source(n) for n in EXAMPLES} | {n: port(n) for n in GAMES}
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(check, programs.items()))

    def test_timed_drive(self):
        cassette = Cassette(timed=True)
        text = SUM + 'save "A"\n5 print x + 1\nsave "B"\n? rewind\nverify "B"\n'
        self.assertEqual(say(text, cassette), ["OK", "OK", "A", "B", "OK", ""])
        self.assertEqual(say('load "B"\n<RUN>', cassette), ["A", "B", "OK", "211", ""])
        self.assertEqual(say("load\n<RUN>", cassette), ["A", "OK", "210", ""])

    def test_verify(self):
        cassette = Cassette()
        text = SUM + 'save "S"\n<RUN>\n? rewind\nverify "S"\n1 word x = 1\n? rewind\n'
        self.assertEqual(
            say(text + 'verify "S"\n', cassette),
            ["OK", "210", "S", "OK", "S", "?17 0", ""],
        )

    def test_commands_and_statements(self):
        for text, want in {
            '1+save "A"': "?6 2",
            'verify "A", a[0 : 5]': "?1 1",
            'save "12345678901234567"': "?3 1",
            'byte a[5]\nsave "A", a[0]': "?1 2",
            'byte a[5]\nsave "A", b[0 : 5]': "?7 2",
            'byte a[5]\nsave "A", a[1 : 5]\n<RUN>': "?7 2",
            'byte a[5]\nsave "A", a[0 : 0]\n<RUN>': "?7 2",
            'byte a[256]\nload "A", a[0 : 257]\n<RUN>': "?7 2",
        }.items():
            with self.subTest(text):
                start = SUM if text[0] == "1" else ""
                self.assertEqual(say(start + text + "\n", Cassette())[0], want)
        text = 'BYTE A[5]\nSAVE "X", A[0 : 5]\nLOAD "", A[1 : 2]\nREWIND\n'
        shown = say(text + "<LIST>", Cassette())
        self.assertEqual([row[4:] for row in shown[:4]], text.splitlines())

    def test_kind_of_stored_programs(self):
        """A program is stored as codes. When they change, so must the kind of file."""
        parts = (codes.STATEMENTS, sorted(codes.OPERATOR.items()), codes.OPERANDS)
        parts += (sorted(codes.SIGNED.items()), codes.SMALL)
        digest = hashlib.sha256(repr(parts).encode()).hexdigest()[:12]
        self.assertEqual((tape.PROGRAM, digest), (3, "9d06d655a207"))

    def test_a_line_after_a_run(self):
        shown = session(SUM + "<RUN>\nprint 5\n? x = 3\nprint 6\n<RUN><LIST>")[0]
        self.assertIn("210\r\n210\r\n5\r\n6\r\n  1 WORD X = 0", shown)
        self.assertIn("  6 PRINT 5\r\n  7 PRINT 6\r\n", shown)


class Data(unittest.TestCase):
    def test_typed_and_compiled_share_tapes(self):
        tapes = []
        for write in MACHINES:
            cassette = Cassette()
            write(DATA, tape=cassette)
            tapes.append(cassette.data)
            for read in MACHINES:
                _, events, _ = read(BACK, tape=Cassette(cassette.data))
                self.assertEqual(screen(events), SHOWN)
        self.assertEqual(tapes, tapes[:1] * len(MACHINES))

    def test_timed_drive(self):
        for run in MACHINES:
            _, events, _ = run(
                DATA + BACK.split("\n", 2)[2].replace("b[5]", "c[5]"),
                tape=Cassette(timed=True),
            )
            self.assertEqual(screen(events), SHOWN)

    def test_a_long_file_does_not_fit(self):
        cassette = Cassette()
        typed('byte a[9]\nsave "A", a[0 : 9]', tape=cassette)
        text = 'byte a[9]\nload "A", a[0 : 8]'
        _, events, _ = typed(text, tape=Cassette(cassette.data))
        self.assertEqual(screen(events), "?7 2\r\n")
        with self.assertRaises(ValueError):
            compiled(text, tape=Cassette(cassette.data))


class Faults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = SUM + 'save "A"\n5 print x + 1\nsave "B"\n'
        cls.zones, cls.pulses = Cassette(), Cassette(timed=True)
        for cassette in (cls.zones, cls.pulses):
            say(text, cassette)

    def cut(self, at, count=1):
        """The recording without some pulses, counted from its start."""
        rows = self.pulses.data.splitlines(True)
        return Cassette(b"".join(rows[:at] + rows[at + count :]), timed=True)

    def test_no_tape(self):
        for text in ('save "A"', "load", "? rewind"):
            self.assertEqual(session(text + "\n")[0], "?14 0\r\n")

    def test_protected(self):
        cassette = Cassette(self.pulses.data, timed=True, protected=True)
        self.assertEqual(
            say('save "C"\nload "A"\n', cassette), ["?15 0", "A", "OK", ""]
        )
        self.assertEqual(cassette.data, self.pulses.data)

    def test_end_of_tape(self):
        cassette = Cassette(self.zones.data)
        self.assertEqual(
            say(SUM + 'load "C"\n<RUN>', cassette), ["A", "B", "?16 0", "210", ""]
        )
        short = Cassette(b"P12/1 3000000000\n", timed=True)
        self.assertEqual(say('save "A"\n', short), ["?16 0", ""])

    def test_damaged_bytes(self):
        """A changed byte never loads. A damaged header hides its file."""
        rng = random.Random(1)
        for _ in range(60):
            data = bytearray(self.zones.data)
            at = rng.randrange(len(data) // 2)
            data[at] ^= rng.randrange(1, 256)
            shown = say(SUM + 'load "A"\n', Cassette(bytes(data)))
            want = ["B", "?16 0"] if at < 256 else ["A", "ERASED", "?17 0"]
            self.assertEqual(shown, [*want, ""], at)

    def test_missing_zone(self):
        data = self.zones.data
        shown = say('load "A"\n<LIST>', Cassette(data[:256] + data[512:]))
        self.assertEqual(shown, ["A", "ERASED", "?17 0", ""])

    def test_lost_pulses(self):
        """After a fault the search finds the next file, wherever it starts."""
        for at in (2, 300, 2000, 3000, 4000, 6500):
            with self.subTest(at):
                damaged = self.cut(at)
                want = ["A", "B", "OK", ""] if at > 2570 else ["B", "OK", ""]
                self.assertEqual(say('load "B"\n', damaged), want)
                if at > 2570:
                    shown = say('load "A"\nload "B"\n', damaged)
                    self.assertEqual(shown, ["A", "ERASED", "?17 0", "B", "OK", ""])

    def test_stop(self):
        def at(ms, first, then):
            text = keys(first) + after(ms, STOP) + after(3000, keys(then))
            return say(text, Cassette(self.pulses.data, timed=True))

        listed = session(SUM + "<LIST>")[0].split("\r\n")
        for ms in (300, 1700, 4000):
            self.assertEqual(at(ms, SUM + 'load "B"\n', "<LIST>"), ["A", *listed])
            self.assertEqual(at(ms, 'load "B"\n', "load\n")[-3:], ["B", "OK", ""])
        self.assertEqual(
            at(6000, SUM + 'load "B"\n', "<LIST>"), ["A", "B", "ERASED", ""]
        )
        text = SUM + 'load "B"\nsave "C"\n'
        self.assertEqual(at(1000, text, "? rewind\nload\n")[-3:], ["A", "OK", ""])
        # A program stops at the statement, which CONTINUE repeats.
        text = 'byte a[9]\nload "X", a[0 : 9]\n<RUN>'
        self.assertEqual(at(500, text, "= 5\n"), ["!2", "5", ""])


# Every kind of line that a native program knows
LINES = """word n = 7
byte a[20]
byte big[512]
integer k = -2
word w[5]
table t = 1, "AB", 200
proc f(x: byte, y)
    word m = 3
    word loc
    if x == 5
        while m < 5
            m += 1
        end
    else if x > 3
        print "NO"
    else
        return
    end
    print x, " ", y + m, " ", loc
end
n = 5
f(n, 300)
for i = 1 to 3
    put t[1 : 2], "ЖЮ"
    w[i] = i * 1000
end
a[0] = "TEXT"
proc g()
    print k : 5, n == 5, w[3], big[511]
end
g()
repeat
    n -= 1
    if n == 2
        break
    end
until not n
put a[0 : 4]
"""
TEXT = """// TEXT
BYTE A[20] = 0
BYTE BIG[512] = 0
WORD W[5] = 0
TABLE T = 1, "AB", 200
WORD N = 0
INTEGER K = 0
BYTE X = 0
WORD Y = 0
WORD M = 0
WORD LOC = 0
WORD I = 0
PROC F(X: BYTE, Y)
M = 3
IF X == 5
WHILE M < 5
M += 1
END
ELSE IF X > 3
PRINT "NO"
ELSE
RETURN
END
PRINT X, " ", Y + M, " ", LOC
END
PROC G
PRINT K : 5, N == 5, W[3], BIG[511]
END
PROC MAIN
N = 7
K = -2
N = 5
F(N, 300)
FOR I = 1 TO 3
PUT T[1 : 2], "ЖЮ"
W[I] = I * 1000
END
A[0] = "TEXT"
G()
REPEAT
N -= 1
IF N == 2
BREAK
END
UNTIL NOT N
PUT A[0 : 4]
END
"""


class Texts(unittest.TestCase):
    """LINE with a name records a program as the text of a native one."""

    def test_text(self):
        # A run changes some codes of the stored program, but not its text.
        self.assertEqual(listed(LINES), TEXT)
        cassette = Cassette()
        session(keyboard_source(LINES)[0] + '<RUN><LINE>"TEXT"\n', tape=cassette)
        other = Cassette()
        session(keyboard_source(LINES)[0] + '<LINE>"TEXT"\n', tape=other)
        self.assertEqual(cassette.data, other.data)

    def test_the_text_compiles(self):
        def check(name):
            text = LINES if name is None else source(name)
            pressed = b"" if name is None else keys(EXAMPLES[name][1])
            want = screen(compiled(text, pressed)[1])
            return screen(native(listed(text), pressed)[2]) == want

        names = [None, *EXAMPLES]
        with ThreadPoolExecutor(6) as pool:
            for name, same in zip(names, pool.map(check, names), strict=True):
                with self.subTest(name):
                    self.assertTrue(same)

    def test_places(self):
        """A line may cross the end of a zone anywhere."""

        def check(n):
            before = "".join(f"{'Q' * (1 + i)} = {n}\n" for i in range(n % 11))
            before += f"q = {'1' * (n % 5 + 1)}\n" * (n % 7)
            head, _, rest = listed(before + LINES, strict=False).partition(
                "PROC MAIN\n"
            )
            return head.startswith("// TEXT\n") and rest.endswith(
                TEXT.partition("PROC MAIN\n")[2]
            )

        with ThreadPoolExecutor(6) as pool:
            self.assertEqual(list(pool.map(check, range(77))), [True] * 77)

    def test_other_files_stay_readable(self):
        text = SUM + 'save "A"\n<LINE>"TEXT"\nsave "B"\n? rewind\nverify "B"\n<RUN>'
        self.assertEqual(
            say(text, Cassette(timed=True)), ["OK"] * 3 + ["A", "B", "OK", "210", ""]
        )

    def test_faults(self):
        self.assertEqual(say(SUM + '<LINE>"T"\n', None), ["?14 0", ""])
        locked = Cassette(protected=True, timed=True)
        self.assertEqual(say(SUM + '<LINE>"T"\n', locked), ["?15 0", ""])

    def test_full_memory(self):
        """A program may use all names and leave no free page."""
        full = keyboard_source(port("chess4"))[0]
        self.assertEqual(say(full + '<LINE>"T"\n', Cassette()), ["OK", ""])

    def test_variables_make_room(self):
        """They are 0 behind a listing, also behind one that STOP has ended."""
        text = (
            keyboard_source(CALLS)[0]
            + '<RUN><LINE>"T"\n= n\n= a[2]\n<RUN>\n7 add(5)\n<RUN>'
        )
        want = ["7", "OK", "0", "0", "7", "8", ""]
        self.assertEqual(say(text, Cassette(timed=True)), want)
        line = keys(keyboard_source(CALLS)[0] + '<LINE>"T"\n')
        stopped = line + after(1500, STOP) + after(4000, keys("= n\n7 add(5)\n<RUN>"))
        self.assertEqual(say(stopped, Cassette(timed=True))[-3:], ["0", "8", ""])

    def test_stop(self):
        text = keys(keyboard_source(port("life"))[0] + '<LINE>"T"\n')
        for ms in (1500, 3000):
            pressed = text + after(ms, STOP) + after(4000, keys("= 5\n"))
            with self.subTest(ms):
                shown = say(pressed, Cassette(timed=True))
                self.assertEqual(shown[-2:], ["5", ""])
                self.assertNotIn("OK", shown)


if __name__ == "__main__":
    unittest.main()
