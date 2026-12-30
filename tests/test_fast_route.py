"""From a program that is typed to one that the Iskra itself has compiled."""

import os
import re
import unittest
from concurrent.futures import ThreadPoolExecutor

from tests.test_fast_common import Programs
from tests.test_fast_meaning import LISTINGS, native
from tools.fast import selfhost
from tools.interactive.examples import EXAMPLES, source
from tools.console import display
from tools.interactive.machines import (
    built_on_iskra,
    compiled,
    listed,
    one_iskra,
    screen,
)
from tools.interactive.observer import run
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

        # The compiler on the Iskra has no fractions and does not compare texts.
        more = r'\bfraction\b|[!=]= "'
        names = [n for n in EXAMPLES if not re.search(more, source(n))]
        self.assertIn("mandelbrot", names)
        self.each(work, names)
        with self.assertRaisesRegex(selfhost.Error, r"\?1 14"):
            built_on_iskra(listed(source("frost")))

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

    def test_games(self):
        """The games without fractions show what the common program shows."""

        def work(port):
            text = re.sub(r"const pace = \d+", "const pace = 0", port.source())
            card = built_on_iskra(listed(text))

            def played(attempt):
                keys = chosen(port.keys, lambda k: since(attempt(k), 0))
                return port.follow(*since(attempt(keys), 0))[1]

            return (
                played(lambda keys: run(card, bytes(4096), keys)[2]),
                played(lambda keys: compiled(text, keys)[1]),
            )

        # A program needs a free page to be listed, and CHESS4 leaves none.
        games = [
            p
            for p in PORTS
            if not re.search(r"(?m)^fraction|^load", p.source())
            and p.name not in ("chess4", "eclipse")
        ]
        self.assertGreater(len(games), 8)
        self.each(work, games)


if __name__ == "__main__":
    unittest.main()
