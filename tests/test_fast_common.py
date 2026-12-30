"""One source on both machines: compiled, and typed at the keyboard."""

import random
import unittest
from pathlib import Path

from tools.fast.common import keyboard_source
from tools.fast.compiler import Compiler
from tools.fast.library import Library
from tools.fast.projects import build, libraries
from tools.fast.runtime import run
from tools.interactive.machines import compiled, screen, typed
from tools.interactive.rom.codes import contact_glyphs
from tools.interactive.rom.machine import after, contacts
from tools.fast.syntax import parse
from tools.trainer import KEYS


class Programs:
    """Random programs that end, use every kind of variable and stay in range. The plain
    ones only have what the compiler on the Iskra knows."""

    def __init__(self, seed, plain=False):
        self.rng = random.Random(seed)
        self.plain = plain
        self.loops = 0
        # Whether a loop can count in G, which the procedure reads too
        self.shared = False

    def expression(self, depth=2):
        pick = self.rng.random()
        if depth and pick < 0.5:
            op = self.rng.choice(
                "+ - * and or xor == != < > <= >= / mod shl shr ^".split()
            )
            right = self.expression(depth - 1)
            if op in ("/", "mod"):
                right = str(self.rng.choice([1, 3, 10, 256, 999]))
            elif op in ("shl", "shr", "^"):
                right = str(self.rng.randrange(12))
            return f"({self.expression(depth - 1)} {op} {right})"
        if depth and pick < 0.6:
            return self.rng.choice(["-", "not "]) + self.expression(depth - 1)
        if depth and pick < 0.62:
            word = self.rng.choice(["integer" if self.plain else "abs", "integer"])
            return f"{word}({self.expression(depth - 1)})"
        if depth and pick < 0.645 and self.plain:
            return self.element()
        if depth and pick < 0.64:
            return self.rng.choice(
                [
                    'line[1 : 3] == "A B"',
                    "line[b mod 4 : 3] != t[1 : 3]",
                    "number(line[4 : 5])",
                ]
            )
        if depth and pick < 0.645:
            # Converter 1 answers any status request with 2 and no data.
            return f"device(36, 4, {self.expression(depth - 1)})"
        if pick < 0.65:
            return f"random({self.rng.choice([6, 256, 1000])})"
        if pick < 0.75:
            return str(self.rng.choice([0, 1, 7, 95, 96, 255, 256, 40000, 65535]))
        return self.rng.choice(["w", "v", "b", "c", "s", "g", self.element()])

    def element(self):
        name, size = self.rng.choice(
            [("few", 5), ("all", 256), ("wide", 9), ("t", 7), ("low", 4)]
        )
        index = self.rng.choice(
            [str(self.rng.randrange(size)), f"w mod {size}", f"b mod {size}"]
        )
        return f"{name}[{index}]"

    def target(self):
        while (name := self.rng.choice(["w", "v", "b", "c", "s", self.element()]))[
            0
        ] == "t":
            pass
        return name

    def block(self, depth, loop):
        rows = []
        for _ in range(self.rng.randint(1, 3)):
            rows += self.statement(depth, loop)
        return rows

    def statement(self, depth, loop):
        kind = self.rng.random()
        if kind < 0.05 and self.plain:
            return [self.rng.choice(['line[4] = "NO"', "put line[b mod 4 : 3]"])]
        if kind < 0.04:
            return [f"line[4 : 6] = {self.expression()}"]
        if kind < 0.05:
            return [self.rng.choice(["output 12", "output 5"])]
        if kind < 0.06:
            return [f"s /= {self.rng.choice([-7, 2, 300])}"]
        if kind < 0.35 or not depth:
            op = self.rng.choice(["=", "=", "+=", "-=", "*="])
            return [f"{self.target()} {op} {self.expression()}"]
        if kind < 0.5:
            width = self.rng.choice(["", " : 7", " : b mod 9"])
            return [
                f'print "W ", {self.expression()}{width}, " ", {self.expression(1)}'
            ]
        if kind < 0.55:
            return [
                self.rng.choice(
                    ["put t[1 : 3]", 'put 65, "SIX LETTERS", b mod 64 + 32']
                )
            ]
        if kind < 0.6 and loop:
            return [
                f"if {self.expression()}",
                self.rng.choice(["break", "continue"]),
                "end",
            ]
        if kind < 0.65 and self.loops < 100:
            return [f"mix({self.expression(1)}, {self.expression(1)})"]
        inside = self.block(depth - 1, loop)
        if kind < 0.8:
            other = ["else", *self.block(depth - 1, loop)] if kind < 0.75 else []
            if kind < 0.7:
                other = [f"else if {self.expression(1)}", *self.block(0, loop), *other]
            return [f"if {self.expression()}", *inside, *other, "end"]
        self.loops += 1
        i = f"i{self.loops}"
        shared = kind < 0.9 and self.shared
        if shared:
            i, self.shared = "g", False
        inside = self.block(depth - 1, True)
        self.shared |= shared
        if kind < 0.9:
            start = self.rng.randrange(5)
            return [f"for {i} = {start} to b mod 6", *inside, "end"]
        if kind < 0.95:
            return [f"{i} = 0", f"while {i} < 4", f"{i} += 1", *inside, "end"]
        return [f"{i} = 0", "repeat", f"{i} += 1", *inside, f"until {i} >= 3"]

    def text(self):
        self.loops = 100
        procedure = self.block(1, False)
        self.loops = 0
        self.shared = True
        main = self.block(2, False) + self.block(2, False)
        head = (
            'byte few[5]\nbyte all[256]\nword wide[9]\ntable t = 1, "ABC", 200, 0, 9\n'
            "byte line[10]\nword g\ninteger low[4]\ninteger s = -300\nword w = 500\nword v\nbyte b = 77\nbyte c\n"
            "proc mix(x, y: byte)\nword z = x + y\nw = z * 3\nc += y\n"
        )
        start = "line[4 : 6] = -17"
        tail = 'print w, " ", v, " ", b, " ", c, " ", s, line[4 : 5] == "0"\nfor n = 0 to 4\nwrite few[n], ",", wide[n], ","\nend'
        if self.plain:
            start = 'line[0] = "   -17"'
            tail = tail.replace('line[4 : 5] == "0"', "line[4]")
        return "\n".join([head + "\n".join(procedure), "end", start, *main, tail])


class CommonLanguage(unittest.TestCase):
    def both(self, text, keys=b"", want=None, strict=True, devices=None):
        with self.subTest(text[:70]):
            events = typed(text, keys, strict, devices=devices)[1]
            shown = screen(events)
            self.assertNotRegex(shown, r"\?\d+ \d+\r")
            native = compiled(text, keys, strict, devices=devices)[1]
            self.assertEqual(screen(native), shown)
            self.assertEqual([c for c, _ in native["W"]], [c for c, _ in events["W"]])
            if want is not None:
                self.assertEqual(shown.replace("\r\n", "\n").rstrip("\n"), want)

    def test_examples(self):
        enter = bytes([81])
        keys = dict(
            game=bytes([5, 0]) + enter + bytes([3, 7]) + enter,
            calculator=bytes([1, 2]) + enter + bytes([14, 9]) + enter,
            frost=bytes(contacts("MO\n-7\nTU\n4\n0\n")),
        )
        for path in sorted(Path("examples/fast/common").glob("*.fi")):
            if path.stem != "mandelbrot":
                self.both(path.read_text(), keys.get(path.stem, b""))

    def test_text_and_numbers(self):
        self.both(
            'print 5 : 4, 7 : 2, "A,B", 65535 : 3, 12 : 7, 0 : 1\nprint\nwrite "NO", 1\n'
            "for i = 0 to 6\nprint 1005 : i\nend"
        )
        self.both(
            'table t = "ABCDE", 33\nbyte copy[4]\nconst from = 1\ncopy[2] = 72\n'
            'word n = 3\nput 65, "LONGER TEXT", t[from : n], t[5], copy[2 : 1]\nat 2, 3',
            want="ALONGER TEXTBCD!H<01>\n\n\t\t\t",
        )

    def test_loops(self):
        self.both(
            "byte b\nfor b = 250 to 255\nwrite b\nend\nprint b\nword n = 5\n"
            "for i = n to n - 1\nprint 0\nend\nfor n = 1 to n + 2\nwrite n\nend\n"
            "for i = 65533 to 65535\nif i == 65534\ncontinue\nend\nprint i\nend",
        )

    def test_shared_counters(self):
        """A loop counts in a variable that others can read."""
        self.both(
            "word i\nproc show()\nwrite i\nend\nfor i = 1 to 3\nshow()\nend\nprint i",
            want="1233",
        )
        self.both(
            "word i = 9\nproc count()\nfor i = 1 to 3\nput 46\nend\nend\ncount()\nprint i",
            want="...3",
        )

    def test_procedures(self):
        self.both(
            "word total\ntwice(4)\ntwice(9)\nprint total\n"
            "proc twice(x: byte)\nword calls\ncalls += 1\nif calls == 2\n"
            "add(x)\nreturn\nend\nadd(x + 256)\nend\n"
            "proc add(x)\ntotal += x\nend",
            want="269",
        )

    def test_random_numbers_repeat(self):
        self.both("for i = 1 to 40\nat random(4), random(9)\nprint random(1000)\nend")

    def test_keys(self):
        self.both(
            "byte k\nkey k\nprint k\nword n\ninput n\nprint n\npoll k\nprint k",
            bytes([44, 1, 2, 81]),
            "44\n12\n12\n255",
        )
        # A wait ends at a key, which the next poll takes.
        text = "byte k\nword n\nwhile k != 9\nwait 1000\npoll k\nn += 1\nprint k\nend"
        text = text.replace("byte k\n", "byte k = 1\n", 1)
        keys = after(300, bytes([5])) + after(1400, bytes([9]))
        self.both(text, keys, "5\n255\n9")

    def test_arrays_of_several_pages(self):
        text = """byte small[9]
byte field[1024]
word i = 1000
for k = 0 to 1023
    field[k] = 65 + k / 16 mod 26
end
field[i] += 9
small[8] = 3
print field[1000], small[8] : 2, field[0] : 3
put field[250 : 12], field[900 : 124], field[i : 2]"""
        letters = "".join(chr(65 + k // 16 % 26) for k in range(1024))
        want = "84 3 65\n" + letters[250:262]
        want += letters[900:1000] + "T" + letters[1001:] + "TK"
        for machine in (typed, compiled):
            shown = screen(machine(text)[1]).replace("\r", "")
            self.assertEqual(shown, want)
        for text in ("byte f[512]\nword i = 512\nf[i] = 1", "byte a[300]"):
            for machine in (typed, compiled):
                with self.subTest(text, machine=machine.__name__):
                    try:
                        self.assertIn("?7 3", screen(machine(text)[1]))
                    except ValueError as exc:
                        self.assertRegex(str(exc), "fault|multiple of 256")

    def test_text_into_an_array(self):
        self.both(
            "byte a[512]\nword n = 254\nfor i = 0 to 511\na[i] = 46\nend\n"
            'a[n] = "ABCDE"\na[0] = "X"\na[n + 1] = "+"\na[511] = "Z"\na[1] = ""\n'
            "put a[253 : 7], a[0], a[1], a[511]",
            want=".A+CDE.X.Z",
        )
        late = 'byte a[300]\nword n = 298\na[n] = "ABC"'.replace("300", "256")
        self.assertIn("?7 3", screen(typed(late)[1]))
        with self.assertRaisesRegex(ValueError, "fault"):
            compiled(late)
        for text in ('word a[9]\na[0] = "A"', 'byte a[2]\na[1] = "AB"'):
            with self.subTest(text), self.assertRaises(ValueError):
                typed(text)

    def test_text_input(self):
        rows = Library(libraries()).rows["glyphs"]
        _, (_, _, _, glyphs, _) = parse("\n".join(rows))[0][0]
        self.assertEqual(list(glyphs), contact_glyphs())
        text = """byte name[300]
write "НИК? "
input name[254 : 4]
put name[254 : 4], "!"
if name[254] == "Д"
    put "ДА"
end
input name[0 : 2]
put name[0 : 2]
word n
input n
print n + 1"""
        text = text.replace("300", "512")
        keys = (
            [KEYS[c] for c in "ДА"] + [81] + [KEYS[c] for c in "XYZ"] + [81, 4, 1, 81]
        )
        self.both(text, bytes(keys), "nИk? Дa\nДa  !ДaXY\nXY41\n42")

    def test_division(self):
        edges = (0, 1, 2, 9, 127, 128, 129, 255, 256, 999, 32768, 65535)
        for op, result in (("/", int.__floordiv__), ("mod", int.__mod__)):
            text = f"proc main(a: word, b: word): word\nreturn a {op} b\nend"
            both = Compiler(text, 2)
            for b in edges[1:]:
                text = f"proc main(a: word): word\na = a {op} {b}\nreturn a\nend"
                constant = Compiler(text, 2)
                for a in edges:
                    with self.subTest(op, a=a, b=b):
                        want = result(a, b)
                        self.assertEqual(run(both, [a, b])[0]["result"], want)
                        self.assertEqual(run(constant, [a])[0]["result"], want)

    def test_waiting_takes_as_long(self):
        for ms in (1, 50, 2000):
            text = f"put 65\nwait {ms}\nput 66"
            events = compiled(text)[1]["D"]
            took = (events[1][1] - events[0][1]) / 10000
            self.assertAlmostEqual(took, ms, delta=0.2 + ms / 100)

    def test_indices_are_checked(self):
        for text in (
            "byte a[5]\nword i = 5\na[i] = 1",
            "word a[5]\nbyte i = 5\nprint a[i]",
            "table t = 1, 2\nword i = 256\nprint t[i]",
            "byte a[256]\nword i = 256\na[i] += 1",
        ):
            with self.subTest(text):
                self.assertIn("?7 3", screen(typed(text)[1]))
                with self.assertRaisesRegex(ValueError, "fault"):
                    compiled(text)

    def test_errors_name_the_line(self):
        for line, text in {
            "2: undeclared total": "// first\ntotal = 1",
            "3: a has elements 0 to 4": "byte a[5]\nword b\nb = a[5]",
            "1: a table holds values up to 255": "table t = 256",
            "2: t is a table": "table t = 1\nt[0] = 2",
            "3: p calls itself": "proc p()\nword x\np()\nend\np()",
            "1: no procedure q": "q(1)",
            "3: p takes 1 arguments": "proc p(x)\nend\np()",
            "2: use == or !=": "word x\nif x = 1\nend",
            "1: unclosed if": "if 1",
            "1: break outside a loop": "break",
            "2: x is declared twice": "word x\nbyte x",
            "1: a call inside an expression needs native": "print f(1)",
        }.items():
            with self.subTest(text), self.assertRaisesRegex(ValueError, line):
                keyboard_source(text)

    def test_relaxed_programs_need_no_declarations(self):
        self.both("x = 3\nprint x + y", want="3", strict=False)

    def test_names(self):
        text = (
            "word a_rather_long_name = 1\nword a_rather_long_number = 2\nword put_1 = 3\n"
            "proc show(n)\nword held = n\nprint held\nend\nshow(a_rather_long_number)\n"
            "print a_rather_long_name, put_1"
        )
        self.both(text, want="2\n13")
        _, origins, names = keyboard_source(text)
        self.assertEqual(names["aratherlong2"], "a_rather_long_number")
        self.assertEqual(origins[4], 4)
        image = build(dict(entry="main.fi", files={"main.fi": text}))
        self.assertIn("a_rather_long_number", image["debug"]["sourceNames"].values())

    def test_procedures_that_never_run_together_share_names(self):
        text = (
            "word total\nproc one(n)\nword x = n + 1\ntotal += x\nend\n"
            "proc two(n)\nword x = n + 2\none(x)\ntotal += x\nend\n"
            "proc three(n)\nword x = n * 2\nfor i = 1 to x\ntotal += i\nend\nend\n"
            "proc four()\nword x\nx += 1\ntotal += x\nend\n"
            "two(5)\nthree(3)\nfour()\nfour()\nprint total"
        )
        self.both(text, want="39")
        names = keyboard_source(text)[2]
        # two calls one, and x in four keeps its value between calls.
        self.assertEqual(names["x"], "one.x/three.x")
        self.assertEqual(names["x2"], "two.x")
        self.assertEqual(names["x3"], "four.x")

    def test_a_value_from_an_earlier_call_keeps_its_own_name(self):
        text = (
            "proc one(n)\nif n\nword x = n\nend\nprint x\nend\n"
            "proc two()\nword x = 9\nprint x\nend\none(5)\ntwo()\none(0)"
        )
        self.both(text, want="5\n9\n5")

    def test_limits_of_the_keyboard(self):
        with self.assertRaisesRegex(ValueError, "line 1: over 122 characters"):
            keyboard_source('put "' + "A" * 122 + '"')
        with self.assertRaisesRegex(ValueError, "too many names"):
            keyboard_source("".join(f"word v{i}\nv{i} = 1\n" for i in range(70)))
        # A short form of a name must not become a word of the language.
        many = "".join(f"word fortune{i}\nfortune{i} = 1\n" for i in range(40))
        self.assertNotIn("for", keyboard_source(many + "word ending\nending = 1")[2])

    def test_signs(self):
        self.both(
            "const low = -5\ninteger i\nword w = 3\nfor i = low to -3\n"
            'print i, " ", i * 2 / w, " ", i mod 2, " ", i shr 1, " ", i < w\nend\n'
            'print -7 / 2, " ", integer(65535), " ", -5 + 9, " ", abs(-3) : 4\n'
            "print -w : 5, -w : 1, 3 - 5",
            want="-5 -3 -1 -3 1\n-4 -2 0 -2 1\n-3 -2 -1 -2 1\n-3 -1 4    3\n"
            "   -3-365534",
        )
        keys = bytes(contacts("-32768\n7\n"))
        self.both("integer a\ninput a\nprint a\ninput a\nprint a", keys)
        for text, key in (
            ("integer a\ninput a", "32768\n"),
            ("word a\ninput a", "65536\n"),
            ("word a = 40000\nprint 2 ^ a", ""),
            ("byte t[4]\nword a = 1234\nt[0 : 3] = a", ""),
            ("byte t[4]\nword a = number(t[0 : 3])", ""),
            ('byte t[4]\nword a = 3\nprint t[a : 3] == "A"', ""),
        ):
            with self.subTest(text):
                key = bytes(contacts(key))
                self.assertRegex(screen(typed(text, key)[1]), r"\?[37] ")
                with self.assertRaisesRegex(ValueError, "fault"):
                    compiled(text, key)

    def test_uses_that_are_refused(self):
        head = "byte t[4]\nword w\n"
        for text, why in (
            ("for i = -3 to 3\nend", "needs integer i"),
            ("w = t[0 : 2]", "needs == or !="),
            ("w = number(5)", "needs name"),
            ('t[0 : 2] = "AB"', "needs name"),
            ("w = 2 ^ -1", "power"),
            ("byte b = -1 / 0", "zero"),
        ):
            with self.subTest(text), self.assertRaisesRegex(ValueError, why):
                keyboard_source(head + text)

    def test_texts_in_the_arguments_of_a_call(self):
        text = 'byte a[3]\na[0] = "A B"\nproc mix(x, y: byte)\nprint x, y\nend\n'
        self.both(text + 'mix(a[0 : 3] == "A B", 7)', want="17")
        self.both(text + 'mix(7, a[0 : 3] != "A B")', want="70")

    def test_elements_with_a_sign_as_bytes(self):
        text = "integer a[2]\na[0] = -190\nput a[0]\nbyte b = a[0]\nprint b, a[0]"
        self.both(text, want="B66-190")

    def test_random_programs(self):
        for seed in range(60):
            self.both(
                Programs(seed).text(),
                strict=False,
                devices=dict(ISKRA_PRINTER="1", ISKRA_ANALOG="0"),
            )


if __name__ == "__main__":
    unittest.main()
