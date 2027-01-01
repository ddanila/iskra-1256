"""Everything in a statement is worked out from left to right."""

import random
import unittest
from concurrent.futures import ThreadPoolExecutor

from tools.fast import selfhost
from tools.interactive.machines import built_on_iskra, compiled, listed, screen, typed
from tools.interactive.observer import run
from tests.test_fast_self import on_host

KINDS = "byte", "word", "integer", "long", "fixed", "decimal", "fraction"
ARRAYS = dict(byte=256, word=128, integer=128, decimal=32, fraction=8)


class Program:
    """A random program whose procedures change what its expressions read.

    The model goes over each statement from left to right. In an assignment to an element
    the index comes first, and then the value. The program compares each result with it.
    """

    def __init__(self, seed):
        self.r = random.Random(seed)
        self.kind = KINDS[seed % len(KINDS)]
        # Only these have arrays, and a function returns no fraction.
        self.arrays = self.kind in ARRAYS
        self.whole = self.kind != "fraction"
        self.seen = {k: self.fit(v) for k, v in dict(x=5, y=2, v=3).items()}
        self.n, self.m, self.at = 1, 2, 0
        self.t = [1, 2, 3, 0]
        self.u = [2, 0, 3, 1]
        self.pages = [[7, 8, 9, 10], [11, 12, 13, 14]]
        self.lines = []
        # A line with DECIMAL takes much room.
        for number in range(1, 4 if self.kind == "decimal" else 9):
            self.statement(number)

    def fit(self, value):
        if self.kind == "fixed":
            return (value + 32768) % 65536 - 32768
        bits = dict(byte=8, word=16).get(self.kind)
        if bits:
            return value % 2**bits
        if self.kind == "decimal":
            return value % 10**16
        return value

    # Each of these gives the text and what works it out.

    def f(self, a):
        """The procedure of that name. It changes everything outside the procedures."""

        def run():
            self.seen["x"] = self.fit(self.seen["x"] + 1)
            self.seen["y"] = self.fit(self.seen["y"] + a)
            self.n = self.n + a & 3
            self.u[self.n] = self.u[self.n] + 1 & 3
            self.at ^= 1
            if self.arrays:
                self.t[self.n] = self.fit(self.t[self.n] + 1)
            return a

        return run

    def index(self, depth=0):
        r = self.r
        pick = r.randrange(5 if depth else 6)
        if pick == 0:
            k = r.randrange(4)
            return str(k), lambda: k
        if pick == 1:
            return "m", lambda: self.m
        if pick == 2:
            return "n", lambda: self.n
        if pick == 3:
            a = r.randrange(4)
            return f"f({a})", self.f(a)
        if pick == 4:
            text, run = self.index(1) if not depth else ("n", lambda: self.n)
            return f"u[{text}]", lambda: self.u[run()]
        (a, first), (b, second) = self.index(1), self.index(1)
        return f"({a} + {b}) and 3", lambda: first() + second() & 3

    def leaf(self):
        r = self.r
        pick = r.randrange(7)
        if pick < 2:
            name = r.choice("xyv")
            return name, lambda: self.seen[name]
        if pick == 2 and self.arrays:
            text, run = self.index()
            return f"t[{text}]", lambda: self.t[run()]
        if pick == 3 and self.kind == "byte":
            text, run = self.index()
            return f"p[{text}]", lambda: self.paged(run())
        if pick < 6:
            a = r.randrange(4)
            name = "g" if self.whole and self.kind != "byte" else "f"
            return f"{name}({a})", self.f(a)
        k = r.randrange(4)
        return str(k), lambda: k

    def paged(self, i):
        return self.pages[self.at][i]

    def value(self, depth=0):
        """An expression with a variable in it, so that its type is known."""
        r = self.r
        if depth == 2 or r.random() < 0.3:
            text, run = self.leaf()
            return text, run
        (a, first), (b, second) = self.value(depth + 1), self.value(depth + 1)
        if a.isdigit() and b.isdigit():
            return a, first
        if self.whole and r.random() < 0.2:
            return f"both({a}, {b})", lambda: self.fit(first() + second())
        op = r.choice("+-") if self.kind != "decimal" else "+"
        sign = 1 if op == "+" else -1

        def run():
            left = first()
            return self.fit(left + sign * second())

        return f"({a} {op} {b})", run

    def typed(self):
        # Numbers and calls alone would have a type of their own.
        a, first = self.value()
        name = self.r.choice("xyv")
        if self.r.random() < 0.5:

            def run():
                left = self.seen[name]
                return self.fit(left + first())

            return f"{name} + {a}", run

        def run():
            left = first()
            return self.fit(left + self.seen[name])

        return f"{a} + {name}", run

    def statement(self, number):
        r = self.r
        text, run = self.typed()
        if r.random() < 0.15:
            other, second = self.typed()
            if self.kind in ("byte", "word"):
                # Without this the differences would have more than one width.
                text, other = (f"{self.kind}({e})" for e in (text, other))
            left = run()
            wanted = left < second()
            self.lines += [f"ok = 0\nif {text} < {other}\nok = 1\nend"]
            self.lines += [f"if ok != {int(wanted)}\nreturn {number}\nend"]
            return
        op = (
            r.choice(["", "", "+", "-"])
            if self.kind != "decimal"
            else r.choice(["", "+"])
        )
        pick = r.random()
        if pick < 0.4 or not self.arrays:
            name = r.choice("xyv")
            target = name
            before = self.seen[name]
            put = lambda value: self.seen.__setitem__(name, value)
        elif self.kind == "byte" and pick < 0.6:
            at, place = self.index()
            target = f"p[{at}]"
            i = place()
            page = self.pages[self.at]
            before = page[i]
            put = lambda value: page.__setitem__(i, value)
        else:
            at, place = self.index()
            target = f"t[{at}]"
            i = place()
            before = self.t[i]
            put = lambda value: self.t.__setitem__(i, value)
        given = run()
        if op:
            given = before + given if op == "+" else before - given
        put(self.fit(given))
        self.lines.append(f"{target} {op}= {text}")
        self.compare(number)

    def compare(self, number):
        tests = [(name, value) for name, value in self.seen.items()]
        tests += [("n", self.n)]
        if self.arrays:
            tests += [(f"t[{i}]", value) for i, value in enumerate(self.t)]
        if self.kind == "byte":
            for page, name in zip(self.pages, ("one", "two")):
                tests += [(f"{name}[{i}]", value) for i, value in enumerate(page)]
        for text, value in tests:
            self.lines.append(f"if {text} != {value}\nreturn {number}\nend")

    @property
    def text(self):
        kind = self.kind
        rows = [f"{kind} x = 5", f"{kind} y = 2", "byte n = 1", "byte u[4]"]
        size = 4
        if self.arrays:
            rows.append(f"{kind} t[{size}]")
        if kind == "byte":
            rows += ["byte one[256]", "byte two[256]", "page p"]
        rows += ["proc f(a: byte): byte", "x += 1"]
        rows.append("y += a" if kind != "decimal" else "y += decimal(a)")
        if kind == "fixed":
            rows[-1] = "y += small(a)"
            rows[-3:-3] = ["proc small(a: byte): fixed", "fixed s = 0"]
            rows[-3:-3] = ["while a != 0", "s += 1", "a -= 1", "end", "return s", "end"]
        rows += ["n = (n + a) and 3", "u[n] = (u[n] + 1) and 3"]
        if self.arrays:
            rows.append("t[n] += 1")
        if kind == "byte":
            rows += ["if p == one", "p = two", "else", "p = one", "end"]
        rows += ["return a", "end"]
        if self.whole and kind != "byte":
            to = "small" if kind == "fixed" else kind
            rows += [f"proc g(a: byte): {kind}", f"return {to}(f(a))", "end"]
        if self.whole:
            rows += [f"proc both(a: {kind}, b: {kind}): {kind}", "return a + b", "end"]
        rows += ["proc main(): byte", "byte ok = 0", "byte m = 2", f"{kind} v = 3"]
        rows += [f"u[{i}] = {n}" for i, n in enumerate([2, 0, 3, 1])]
        if self.arrays:
            rows += [f"t[{i}] = {n}" for i, n in enumerate([1, 2, 3, 0])]
        if kind == "byte":
            rows.append("p = one")
            for name, first in ("one", 7), ("two", 11):
                rows += [f"{name}[{i}] = {first + i}" for i in range(4)]
        return "\n".join([*rows, *self.lines, "return 0", "end", ""])


class Order(unittest.TestCase):
    def test_random_programs(self):
        """The model and both compilers agree."""

        def check(seed):
            program = Program(seed)
            try:
                made = selfhost.compile_and_run(program.text)["result"]
            except selfhost.Error as error:
                # The code of one statement does not fit a page.
                self.assertEqual(error.code, 2, program.text)
                return program, 0, on_host(program.text)
            return program, made, on_host(program.text)

        selfhost.generation(1)
        with ThreadPoolExecutor(6) as pool:
            for program, *found in pool.map(check, range(210)):
                with self.subTest(program.kind):
                    self.assertEqual(found, [0, 0], program.text)

    def test_random_numbers(self):
        """FAST Interactive draws them in the same order as both compilers."""
        head = "byte a[8]\nfraction f[8]\nfraction x = 5\nword n = 0\nfor j = 1 to 9\n"
        tail = "end\nfor i = 0 to 7\nprint a[i], f[i]\nend\nprint x, n\n"
        rows = (
            "a[random(6)] = random(6)",
            "a[random(6)] += random(6)",
            "a[random(3)] = a[random(4)] + 5",
            "a[random(6)] = 7",
            "f[random(6)] = random(6) * 1.5",
            "f[random(6)] -= random(6) * 1.5",
            "n = random(9) * 9 - random(9)",
            "x = random(9) - random(9) * 1.5 + x",
        )

        def check(row):
            text = f"{head}{row}\n{tail}"
            card = built_on_iskra(listed(text))
            made = run(card, bytes(4096), b"")[2]
            return [screen(e) for e in (typed(text)[1], compiled(text)[1], made)]

        selfhost.generation(1)
        with ThreadPoolExecutor(6) as pool:
            for row, found in zip(rows, pool.map(check, rows)):
                with self.subTest(row):
                    self.assertEqual(found, found[:1] * 3)


if __name__ == "__main__":
    unittest.main()
