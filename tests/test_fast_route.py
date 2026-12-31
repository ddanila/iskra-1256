"""From a program that is typed to one that the Iskra itself has compiled."""

import os
import re
import unittest
from concurrent.futures import ThreadPoolExecutor

from tests.test_fast_common import Programs
from tests.test_fast_meaning import LISTINGS, native
from tests.test_fractions import Formulas
from tools.fast import selfhost
from tools.interactive.examples import EXAMPLES, source
from tools.console import display
from tools.interactive.machines import (
    built_on_iskra,
    compiled,
    listed,
    one_iskra,
    screen,
    typed,
)
from tools.interactive.observer import Cassette, run
from tools.interactive.ports import PORTS, chosen, since
from tools.interactive.rom.machine import contacts

# Statements, and what they show
SHOWN = [
    ('put 65, "B", 67', "ABC"),
    ('print "A", 5 : 4, -7, i : 3', "A   5-7 -5\r\n"),
    ('print "A", 65535, ""\nprint ""\nwrite "B"', "A65535\r\n\r\nB"),
    ('name[2] = "ISKRA"\nput name[3 : 3], t[1 : 2]', "SKRBC"),
    ("at 2, 3\nput 65", "<01>\n\n\t\t\tA"),
    ('write 3 ^ 5, " ", n qmul 8192, " ", i slt n, " ", 100 norm 1', None),
    # Both sides are always worked out.
    ("for k = 1 to 3\nif k == 9 and random(9) > 0\nend\nend\nwrite random(999)", None),
    ("if a == 200 or random(9) > 0\nend\nwrite random(999)", None),
    ("if n > 9999 or a > 1 and i < 0 or random(2) > 5\nwrite 1\nend", "1"),
]
HEAD = 'table t = "ABCD"\nbyte name[9]\nword n = 1000\ninteger i = -5\nbyte a = 200\n'
# How often there is a new number while the program looks for keys
KEYS = """byte k
word n
repeat
repeat
n = random(9)
poll k
until k != 255
print k
until k == 4
wait 60000
key k
print k
input n
print n * 2
input name[1 : 4]
put name[1 : 4]
"""
# What random formulas do not have. Each part goes on with the values of the one before.
FRACTIONS = """const g = 9.81
const h = -0.5
fraction x = 1.5
fraction y
fraction t[20]
fraction u[50] = 0
byte a[256]
word n = 7
integer i = -4
proc add(v: word)
y += v / 4.0
end
proc area(r: word): word
fraction q = r * r * 3.1415927
u[1] = q
return integer(q)
end
proc main
print y, " ", u[1]
add(3)
add(integer(x * 10))
print y, " ", area(3), " ", u[1]
{}
end
"""
PARTS = [
    """print g * 2, " ", h, " ", h * -3
for n = 0 to 19
t[n] = n * 1.5 - 3
end
n = 7
t[x * 2 + 1] += t[x + 3] / 2
t[n] *= t[t[4]] + t[n - 1]
u[49] = t[n]
print t[4], " ", t[7], " ", u[49], u[48]
u[area(1) - 2] = x + area(2)
print u[1]""",
    """a[0] = " 12.5E1  -3.75 "
x = number(a[0 : 8])
y = x + number(a[8 : 7]) * number(a[8 : 7])
print x, " ", y, " ", number(a[0 : 4]) + 1.5
a[n : 10] = y * 100
put a[0 : 20]
a[x / 50 : y - 130] = x / 3
put a[0 : 20]
print 1.5 * (a[2 : 2] == "2.") + (a[1 : 2] == a[1 : 2])""",
    """if x > 2 or y < -3 or n == 7 and x == 1.5
print "A"
end
if not (x > 1) or x - 1.5
print "B"
else
print "C"
end
while x < 100
x = x * 3
n += 1
if n == 9
continue
end
print x, " ", n
end
repeat
y -= 0.5
until y <= 2
print y""",
    """print x : 8.3, "!", x : 5.1, "!", h : 12.4, x : n + 3, "!", h : n * 2 + 1
fraction w = 9.2
write x : w, n, "A", h
put 65 + x
at integer(x), integer(y)
print sqrt(x * x + 4) - atan(1) * 4, " ", tan(0.5), " ", exp(1), " ", 2 ^ 0.5""",
    """input x
print x * 2
input x
input n
print x / n""",
]
FAULTS = """print 1E63 * 10
print 1 / (x - 1.5)
print sqrt(h)
print ln(0.0)
print t[20 + n]
n = integer(1E5 * x)
a[0 : 3] = 1.23456
x = number(a[0 : 4])"""


def as_command(text):
    """A statement of native FAST that common programs do not have"""
    return re.search("qmul|slt|norm", text)


class Route(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        selfhost.generation(1)

    def each(self, work, cases):
        with ThreadPoolExecutor(min(8, os.cpu_count())) as pool:
            for case, (got, want) in zip(cases, pool.map(work, cases)):
                with self.subTest(str(case)[:70]):
                    self.assertEqual(got, want)

    def shown(self, text, keys=b""):
        return screen(run(built_on_iskra(text), bytes(4096), keys)[2])

    def test_examples(self):
        def work(name):
            text, keys = source(name), bytes(contacts(EXAMPLES[name][1]))
            return self.shown(listed(text), keys), screen(compiled(text, keys)[1])

        self.each(work, EXAMPLES)

    def test_one_iskra(self):
        """Typed, written to tape, compiled and started without another computer."""
        text = "byte a\nfor a = 1 to 5\nprint a, a * a : 5\nend\n"
        *asked, made, ran = one_iskra(text)
        questions = "SOURCE TAPE\r\n", "COMPILER TAPE\r\n", "NEW TAPE Y/N"
        self.assertEqual([s.shown for s in asked], list(questions))
        self.assertEqual(made.shown, "OK")
        self.assertEqual((ran.why, ran.pc), ("stop", selfhost.STOP))
        self.assertEqual(display(ran.shown.encode()), screen(compiled(text)[1]))

    def test_statements(self):
        def work(case):
            body, want = case
            if as_command(body):
                text = f"{HEAD}proc main\n{body}\nend\n"
                return self.shown(text), native(text)[1]
            text = HEAD + body
            shown = screen(compiled(text)[1])
            if want is not None:
                self.assertEqual(shown, want)
            return self.shown(listed(text)), shown

        self.each(work, SHOWN)
        # The compiler on the Iskra has arrays outside the procedures only.
        texts = [c for c in LISTINGS if not re.search(r"main\nbyte \w+\[", c[0])]
        self.each(lambda case: (self.shown(case[0]), case[1]), texts)

    def test_keys(self):
        text = "byte name[9]\n" + KEYS
        # A key after 20 and 40 million ticks, then others as soon as they are wanted
        late = bytes([254, 1, 49, 45])
        keys = late + b"\7" + late + b"\4" + late + b"\5" + bytes(contacts("12\nAB\n"))
        want = screen(compiled(text, keys)[1])
        self.assertRegex(want, "7\r\n4\r\n5\r\n")
        self.assertEqual(self.shown(listed(text), keys), want)

    def test_random_programs(self):
        def work(seed):
            text = Programs(seed, plain=True).text()
            made = self.shown(listed(text, strict=False))
            return made, screen(compiled(text, strict=False)[1])

        self.each(work, range(40))

    def test_fractions(self):
        numbers = bytes(contacts("-2.5E1\n.75\n3\n"))

        def work(part):
            text, keys = FRACTIONS.format(part), numbers * ("input" in part)
            return self.shown(text, keys), native(text, keys)[1]

        self.each(work, PARTS)

        def stops(line):
            text = FRACTIONS.format(line)
            for go in (self.shown, native):
                with self.assertRaises(ValueError):
                    go(text)
            return None, None

        self.each(stops, FAULTS.split("\n"))

    def test_random_formulas(self):
        def work(seed):
            text = Formulas(seed).text()
            try:
                shown = screen(typed(text)[1])
            except ValueError:  # an endless loop or a constant out of range
                return None, None
            # An error shows as a question mark. Then there may be less to list.
            return shown if "?" in shown else self.shown(listed(text)), shown

        self.each(work, range(40))

    def test_ports(self):
        """The ported programs show what the common program shows."""

        def work(port):
            text = re.sub(r"const pace = \d+", "const pace = 0", port.source())
            card = built_on_iskra(listed(text))
            recorded = port.tapes and port.tapes()[1]

            def tape():
                return recorded and Cassette(recorded)

            def played(attempt):
                keys = chosen(port.keys, lambda k: since(attempt(k), 0))
                return port.follow(*since(attempt(keys), 0))[1]

            shown = (
                played(lambda keys: run(card, bytes(4096), keys, tape=tape())[2]),
                played(lambda keys: compiled(text, keys, tape=tape())[1]),
            )
            if port.name == "life":
                # A key ends it after some time, and the faster program gets further.
                both = min(map(len, shown))
                self.assertGreater(both, 2)
                return tuple(pictures[:both] for pictures in shown)
            return shown

        # This one does not fit the card.
        self.each(work, [p for p in PORTS if p.name != "izluchatel"])


if __name__ == "__main__":
    unittest.main()
