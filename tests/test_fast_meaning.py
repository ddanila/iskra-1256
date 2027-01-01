"""Widths, signs and statements mean the same in every kind of FAST program."""

import unittest
from concurrent.futures import ThreadPoolExecutor

from tests.test_fast_self import Endless, Program, on_host
from tools.fast.projects import build
from tools.fast.runtime import read
from tools.interactive.machines import compiled, screen, typed
from tools.interactive.observer import run

# Statements of a program whose last line gives a word, and that word.
RESULTS = [
    ("return a + a", 400),
    ("return a * a", 40000),
    ("return byte(a + a)", 144),
    ("return a - 201", 65535),
    ("return byte(a - 201)", 255),
    ("return (a + a) shr 4", 25),
    ("return (a + a) / 2", 200),
    ("byte x = a + a\nreturn x", 144),
    ("byte x = 300\nreturn x", 44),
    ("sbyte x = a\nreturn x + 0", 65480),
    ("return n > a + a", 1),
    ("return a shl 1", 400),
    # An integer gives the whole expression a sign.
    ("return i / 2", 65534),
    ("return (n + i) / 2", 497),
    ("return i < n", 1),
    ("return word(i) < n", 0),
    ("return (i shr 1) + 0", 65533),
    ("return abs(i) + 1", 6),
    ("return max(i, 3)", 3),
    ("return min(i, 3)", 65531),
    # An index and an argument are expressions of their own.
    ("return v[a - 199] + i", 2),
    ("return twice(n shr 1) + i", 995),
    # So is the right side of an update.
    ("word far = 40000\ni *= far > n\nreturn i", 65531),
    ("n -= a\nn /= 3\nreturn n", 266),
    # A counter without a declaration holds its limits.
    ("word sum\nfor k = 1 to 300\nsum += k\nend\nreturn sum", 45150),
    ("word sum\nfor k = 250 to 255\nsum += k\nend\nreturn sum", 1515),
    ("word sum\nfor k = 300 downto 298\nsum += k\nend\nreturn sum", 897),
    ("integer k\nword sum\nfor k = -5 to -3\nsum += k\nend\nreturn sum", 65524),
    ("sbyte k\nword sum\nfor k = 2 downto -3\nsum += k\nend\nreturn sum", 65533),
    ("sbyte k\nword sum\nfor k = -5 to i\nsum += k\nend\nreturn sum", 65531),
    ("return n qmul 8192", 2000),
    ("return i slt n", 1),
    ("return 3 ^ 5", 243),
    # TRUE is the number 1 beside a number below zero.
    ("return 10 + word(true) - -100", 111),
    ("return true - -100", 101),
    ("bool x = true\nbool y = not min(x, 3)\nreturn y + 2", 2),
]
HEAD = """byte v[4]
proc twice(x: word): word
return x + x
end
proc main(): word
byte a = byte(peek(10)) or 200
word n = 1000 + v[0]
integer i = -5
for z = 0 to 3
v[z] = z * 7
end
a = 200
"""
ERRORS = [
    ("for k = -5 to 3\nend", "declared counter"),
    ("return 1 / 0", "division by zero"),
    ("return v[4]", "range"),
    ("return 2 ^ -1", "power"),
    ("word w[4]\nreturn w + 1", "aggregate"),
    ("a = 1 == 2 == 3 =", "assigns"),
    ('print "~"', "no character"),
    ("print 5 : 3 : 2", "unexpected :"),
    ("at 5", "row and a column"),
    ("key 5", "needs a variable"),
]
SHOWN = [
    ('print "A", 5 : 4, -7', "A   5-7\r\n"),
    ("print 65535, i", "65535-5\r\n"),
    ('write "LONGER"\nprint', "LONGER\r\n"),
    ('put 65, "B", 67\nprint', "ABC\r\n"),
    ('name[2] = "ISKRA"\nput name[3 : 3]\nprint', "SKR\r\n"),
    ("print a * a", "40000\r\n"),
]


LISTINGS = [
    ('WORD X = 3\nPROC MAIN\nPRINT "A", X == 3 // aa\nEND\n', "A1\r\n"),
    ("proc a\nput 65\nend\nproc main\na()\nend\n", "A"),
    ("proc a(x, y: byte)\nprint x, y\nend\nproc main\na(300, 5)\nend\n", "3005\r\n"),
    # A local name hides a global one.
    (
        "word x = 7\nproc a(x: word)\nprint x\nend\nproc b()\nbyte x = 1\nprint x\nend\n"
        "proc main\na(300)\nb()\nprint x\nend\n",
        "300\r\n1\r\n7\r\n",
    ),
    (
        "byte a[10] = 7\nword w[128] = 300\nbyte big[512] = 1\ninteger v[4] = -5\n"
        "byte one[1] = 9\nproc main\nbyte b[256] = 8\n"
        "print a[0], a[9], w[0], w[127], big[0], big[511], v[3], one[0], b[255]\nend\n",
        "7730030011-598\r\n",
    ),
]
# Parts of texts and fractions next to what only native programs have
MIXED = """byte a[256]
string name[8]
fraction half = 0.5
fraction most[4]
proc tell_a(x: word): word
return x * 2
end
proc less(): integer
return -9
end
proc is_yes(at: word): byte
return a[at : 3] == "YES"
end
proc main()
a[0] = "YES 12"
page p = a
word i1 = 4
word at = tell_a(2)
fraction x = 1.5
append(name, 78)
for i = 3 downto 0
most[i] = i * half
end
print is_yes(0), is_yes(1), number(a[at : 2]) + tell_a(1), byte(number(a[4 : 2]) shl 5)
if a[0 : 3] != "NO" and p[0] == "Y"
write "+"
else if x > 1
write "-"
end
print most[3] * x, integer(x + half), i1, name[0] == "N"
a[4 : 4] = less() / 2 + 1
put a[4 : 4]
x += tell_a(3)
print x,
    -less() : 4
end
"""
REFUSED = [
    ('byte a[4]\nproc main\nif a[0 : 2] < "AB"\nend\nend\n', "3: .*needs == or !="),
    ("proc main\nword n\nfraction x = 0.5\nn = x\nend\n", "4: .*needs integer"),
    ("word n\nproc main\nn = number(a[0 : 2])\nend\n", "3: undeclared a"),
    ("proc main\nbyte a[4]\na[0 : 2] = 5\nend\n", "3: a belongs outside"),
    ("proc main\nfraction x = 1.5\nx = f(x)\nend\n", "3: no procedure f"),
    ("word x\nproc main\nx = 1\nword x = 2\nend\n", "declared further down"),
    ("proc main\nword x\nbyte x\nend\n", "duplicate name x"),
    ("byte n\nproc main\nbyte a[4] = n\nend\n", "begin with a number"),
]


def native(text, keys=b"", files=(), **more):
    """The result of a native program and what it shows."""
    image = build(
        dict(entry="main.fast", files={"main.fast": text, **dict(files)}, **more)
    )
    debug = image["debug"]
    stops = {"DONE": debug["done"], "FAULT": debug.get("rangeTrap", 65535)}
    _, ram, events = run((image["bytes"], image["kind"], stops), bytes(4096), keys)
    cells = debug["frames"]["main"]["result"]
    return (read(ram, cells) if cells else None), screen(events)


class Meaning(unittest.TestCase):
    def check(self, body, **more):
        return native(HEAD + body + "\nreturn 0\nend\n", **more)[0]

    def test_results(self):
        def one(case):
            body, _, opt = case
            return case, self.check(body, opt=opt)

        cases = [(*case, opt) for case in RESULTS for opt in (0, 1, 2)]
        with ThreadPoolExecutor(6) as pool:
            for (body, want, opt), got in pool.map(one, cases):
                with self.subTest(body, opt=opt):
                    self.assertEqual(got, want)

    def test_counters_of_other_files(self):
        """A loop counts in a global variable, but not in that of another file."""
        library = (
            "export proc turns(): byte\n    byte n = 0\n    for i = 1 to 3\n"
            "        n += i\n    end\n    return n\nend\n"
        )
        text = (
            'import "count.fast"\nword i = 50\nbyte k = 0\nproc own()\n'
            "    for k = 1 to 4\n    end\nend\nproc main(): byte\n    own()\n"
            "    return turns() + i + k\nend\n"
        )
        for level in (0, 1, 2):
            found = native(text, files={"count.fast": library}, opt=level)
            self.assertEqual(found[0], 60)

    def test_errors(self):
        for body, why in ERRORS:
            with self.subTest(body), self.assertRaisesRegex(ValueError, why):
                self.check(body)

    def test_random_programs(self):
        """The model of the test for the compiler on the Iskra knows all rules."""

        def one(seed):
            program = Program(seed)
            try:
                want = program.result()
            except Endless:
                return None
            try:
                return seed, want, on_host(program.text)
            except ValueError as exc:
                if "exceeds" in str(exc) or "exhausted" in str(exc):
                    return None
                raise

        with ThreadPoolExecutor(6) as pool:
            done = [r for r in pool.map(one, range(5000, 5200)) if r]
        self.assertGreater(len(done), 100)
        for seed, want, got in done:
            with self.subTest(seed=seed):
                self.assertEqual(got, want)

    def test_screen(self):
        """A native program and a common one show the same."""
        common = "byte name[9]\nbyte a = 200\ninteger i = -5\n"
        for body, want in SHOWN:
            text = (
                f"byte name[9]\nproc main()\nbyte a = 200\ninteger i = -5\n{body}\nend"
            )
            with self.subTest(body):
                self.assertEqual(screen(typed(common + body)[1]), want)
                self.assertEqual(screen(compiled(common + body)[1]), want)
                self.assertEqual(native(text)[1], want)

    def test_a_listing_as_a_program(self):
        """What FAST Interactive writes to tape reads like any native program."""
        for text, want in LISTINGS:
            for opt in (0, 1, 2):
                with self.subTest(text, opt=opt):
                    self.assertEqual(native(text, opt=opt)[1], want)
        shown = "1014128\r\n+2.25241\r\n  -37.5   9\r\n"
        for opt in (0, 2, "s"):
            with self.subTest(opt=opt):
                self.assertEqual(native(MIXED, opt=opt)[1], shown)
        for text, error in REFUSED:
            with self.subTest(text), self.assertRaisesRegex(ValueError, error):
                native(text)


if __name__ == "__main__":
    unittest.main()
