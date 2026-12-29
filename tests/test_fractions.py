"""Fractions of FAST: the shared library, and typed against compiled programs."""

import random
import re
import unittest
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

from tools.fast import functions
from tools.fast.grammar import FUNCTIONS, Parser, fraction, fraction_text
from tools.interactive import fractions
from tools.interactive.machines import compiled, screen, typed
from tools.interactive.rom.machine import contacts


class Library(unittest.TestCase):
    def test_operations_are_exact(self):
        for seed, name in enumerate(fractions.OPERATIONS):
            pairs = fractions.operands(name, random.Random(seed), fractions.PAIRS)
            self.assertEqual(fractions.wrong(name, pairs), [], name)

    def test_errors_of_functions(self):
        # Units of the last digit. The tangent is the worst next to its poles.
        limits = dict.fromkeys(("sqrt", "ln", "exp"), 0.51)
        limits |= {"sin": 1.5, "cos": 1.5, "atan": 2.5, "tan": 12}
        self.assertEqual(set(limits), set(FUNCTIONS))
        for name, limit in limits.items():
            self.assertLess(max(fractions.errors(name, fractions.PAIRS)), limit, name)

    def test_no_slower_than_p7(self):
        rng = random.Random(1)
        products = fractions.operands("mul", rng, fractions.PAIRS)
        self.assertLess(fractions.milliseconds("CALL fr_mul", products), 3.5)
        for name, limit in {"sqrt": 45, "sin": 72}.items():
            argument = fractions.FUNCTIONS[name][1]
            pairs = [(argument(rng), 1) for _ in range(fractions.PAIRS)]
            self.assertLess(fractions.milliseconds("CALL fr_" + name, pairs), limit)

    def test_tables_are_generated(self):
        self.assertEqual(functions.write(), functions.LIBRARY.read_text())

    def test_constants(self):
        for (
            text
        ) in "0.0 0.1 .5 2. 1E3 1.25E-7 9.9999999E63 1E-64 123456789012.0".split():
            value = fraction(text)
            digits = Decimal(text if text[-1] != "." else text + "0")
            exact = len(digits.normalize().as_tuple().digits) <= 8
            if exact:
                self.assertEqual(value, fractions.pack(digits), text)
            self.assertEqual(fraction(fraction_text(value)), value, text)
        # Further digits are cut.
        self.assertEqual(fraction("0.123456789"), fractions.pack("0.12345678"))
        for text in ("1E64", "1E-65", "0.1E-64"):
            with self.assertRaises(ValueError):
                fraction(text)


class Formulas:
    """Random programs that calculate with fractions and whole numbers."""

    HEAD = """fraction x = 1.5
fraction y = 0.75
fraction z = -20 / 7
fraction t[4]
word n = 7
integer i = -13
byte b = 200
word w[3]
byte s[12]
const k = 2.5
const c = -3
for j = 0 to 3
t[j] = j + 0.3
end
s[0] = "12.75"
w[2] = 1000
"""

    def __init__(self, seed):
        self.rng = random.Random(seed)

    def leaf(self):
        small = "0 1 2 7 95 96 300 65535"
        points = "0.5 1.0 3.25 0.001 12.5 2.0 99.99 1E3 1.5E-7 123456.0"
        names = "x y z n i b k c w[2] t[0] t[n_mod_4] t[x_*_0.0_+_1] random(9)"
        others = 'integer(x) integer(n_/_3) number(s[0_:_2]) (s[0_:_2]_==_"12")'
        words = self.rng.choice([small, points, points, names, names, others]).split()
        return self.rng.choice(words).replace("_", " ")

    def expression(self, depth=2):
        def inner():
            return self.expression(depth - 1)

        pick = self.rng.random()
        if not depth or pick < 0.15:
            return self.leaf()
        if pick < 0.62:
            return f"{inner()} {self.rng.choice('+-*+-*/')} {inner()}"
        if pick < 0.72:
            return f"({inner()})"
        if pick < 0.8:
            word = self.rng.choice(["-", "abs", "sin", "cos", "atan"])
            return f"{word}({inner()})"
        if pick < 0.86:
            op = self.rng.choice(["<", ">", "==", "!=", "<=", ">="])
            return f"({inner()} {op} {inner()})"
        if pick < 0.9:
            return f"({inner()} {self.rng.choice(['and', 'or'])} {inner()})"
        if pick < 0.93:
            return "not " + self.leaf()
        if pick < 0.96:
            power = self.rng.choice(["2.0", "0.5", "-1.0"])
            return f"abs({self.leaf()}) ^ {power}"
        return f"{self.rng.choice(['ln', 'sqrt'])}(abs({self.leaf()}) + 1)"

    def statement(self):
        e, choice = self.expression, self.rng.choice
        kind = self.rng.randrange(7)
        if kind < 2:
            name = choice(["x", "y", "z", "t[n mod 4]", "t[2]"])
            return f"{name} {choice(['=', '=', '+=', '-=', '*='])} {e()}"
        if kind < 4:
            width = choice("12 9.3 14.6 n_+_0.2 n 20.0 15.7".split()).replace("_", " ")
            return f'print {e()}, " ", {e(1)} : {width}, "!"'
        if kind == 4:
            value = choice(["integer({})", "random({}) + 1", "abs(integer({}) - 1)"])
            name = choice(["n", "i", "b", "w[n mod 3]"])
            return f"{name} {choice(['=', '+=', '-='])} {value.format(e(1))}"
        if kind == 5:
            return f"if {e()}\nprint 1\nelse\nn = {self.rng.randrange(9)}\nend"
        return f"for j = 0 to 2\nt[j] = {e(1)} + j / 8\nprint t[j]\nend"

    def text(self):
        rows = [self.statement() for _ in range(8)]
        return self.HEAD + "\n".join([*rows, 'print "END ", x, " ", y, " ", z']) + "\n"


def both(text, keys=b""):
    """What each machine shows, or None if the program stops with an error."""
    shown = screen(typed(text, keys)[1])
    if re.search(r"\?\d", shown):
        shown = None
    try:
        other = screen(compiled(text, keys)[1])
    except ValueError:
        other = None
    return shown, other


class Programs(unittest.TestCase):
    def check(self, want, text, keys=""):
        shown = both(text, bytes(contacts(keys)))
        self.assertEqual([s and s.split() for s in shown], [want.split()] * 2, text)

    def test_what_is_a_fraction(self):
        self.check("0 0.33333333 0.33333333", 'print 1 / 3, " ", 1.0 / 3, " ", 1 / 3.0')
        self.check("0.33333333", "fraction y\ny = 1 / 3\nprint y")
        self.check(
            "3 -3 3", 'print integer(3.9), " ", integer(-3.9), " ", integer(11 / 3)'
        )
        self.check("0.3", "fraction x = 0.1\nx += 0.2\nprint x")
        self.check("1", "fraction x = 0.1\nprint x + 0.2 == 0.3")
        self.check("65536.5 -1.5", 'integer i = -1\nprint 65535 + 1.5, " ", i - 0.5')
        self.check("1 0 1", 'print 0.5 and 2, " ", not 0.5, " ", 0.0 or 3')

    def test_conditions_cut(self):
        self.check(
            "NO YES",
            'if 0.9\nprint "YES"\nelse\nprint "NO"\nend\nif 1.1\nprint "YES"\nend',
        )

    def test_formats(self):
        # Digits after the last are cut, as in П7.
        self.check(
            "0.666! 0.66! 0! 1234.5!",
            'print 2 / 3.0 : 5.3, "! ", 2 / 3.0 : 4.2, "! ", 0.9 : 1.0, "! ", 1234.5, "!"',
        )
        self.check(
            "1.5E12! 2.5E-10! 12345678 0.0001",
            'print 1.5E12, "! ", 2.5E-10 : 9, "! ", 12345678.0, " ", 0.0001',
        )
        shown = screen(typed('print 1.5E12 : 9, "!", 2.0 / 3 : 8.3, "!"')[1])
        self.assertEqual(shown.split("\n")[0].rstrip(), "   1.5E12!   0.666!")

    def test_arrays_and_text(self):
        self.check(
            "0.1 0.2 0.3 0.125 0.25",
            """fraction t[3]
byte a[10]
for i = 0 to 2
    t[i] = (i + 1) / 10
end
print t[0], " ", t[1], " ", t[2]
a[0 : 10] = 1.0 / 8
put a[0 : 10], " "
a[0] = "  0.25    "
print number(a[0 : 10]) + 0.0""",
        )

    def test_input(self):
        self.check(
            "-2.5 5 1.5E-3 0.003 7 14",
            "fraction x\ninput x\nprint x * -2\ninput x\nprint x * 2\ninput x\nprint x * 2",
            "-2.5\n1.5E-3\n7\n",
        )

    def test_a_whole_target_keeps_its_place(self):
        self.check(
            "4 9 3",
            """word n = 7
word m[3]
fraction x = 4.5
n = integer(x)
m[n - 3] = integer(x * 2)
print n, " ", m[1], " ", integer(x - 1)""",
        )

    def test_errors(self):
        errors = {
            "x = 1 / 0": 11,
            "x = ln(0)": 3,
            "x = sqrt(-1)": 3,
            "x = 1E40 * 1E40": 3,
            "x = (-2) ^ 0.5": 3,
            "x = 0 ^ -1": 11,
            "n = integer(70000.0)": 3,
            "t[n - 2] = 1": 7,
            "input n": 3,
        }
        head = "fraction x\nfraction t[3]\nword n = 5\n"
        for row, code in errors.items():
            keys = bytes(contacts("2.5\n" if "input" in row else ""))
            shown = screen(typed(head + row + "\n", keys)[1])
            self.assertIn(f"?{code} 4", shown, row)
            with self.assertRaises(ValueError, msg=row):
                compiled(head + row + "\n", keys)
        # Too small is 0.
        self.check("0", "print 1E-40 * 1E-40")

    def test_what_is_refused(self):
        head = "fraction x\nword n\nproc p(a)\nend\n"
        for row, why in {
            "n = x": "integer",
            "p(x)": "integer",
            "for i = 0 to x": "integer",
            "wait 0.5": "integer",
            "word m = 1.5": "integer",
            "x = x mod 2": "whole numbers",
            "x = n shl 2": "whole numbers",
            "fraction t[51]": "elements",
            "decimal d": "native",
            "proc q(a: fraction)": "parameter",
            "const y = 1.0 / 3": "constant",
        }.items():
            with self.assertRaisesRegex(ValueError, why, msg=row):
                Parser().parse(head + row + "\n")

    def test_random_programs(self):
        def one(seed):
            text = Formulas(seed).text()
            try:
                shown = screen(typed(text)[1])
            except ValueError:  # an endless loop or a constant out of range
                return text, None, None
            # Error 8 means that an expression is nested too deeply to type.
            return text, *((None, None) if "?8 " in shown else both(text))

        with ThreadPoolExecutor(4) as pool:
            found = list(pool.map(one, range(40)))
        for text, first, second in found:
            self.assertEqual(first, second, text)
        self.assertGreater(sum(first is not None for _, first, _ in found), 20)
