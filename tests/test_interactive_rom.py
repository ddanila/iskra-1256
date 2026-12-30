"""The resident ROM that stores a program once, driven from its keyboard."""

import random
import re
import unittest
from pathlib import Path

from tools.interactive.examples import EXAMPLES
from tools.interactive.release import EDIT, PARTS, replay, verify
from tools.interactive.rom.machine import after, contacts, session
from tools.trainer import KEYS

PRECEDENCE = {
    **{"or": 1, "xor": 2, "and": 3},
    **dict.fromkeys(("<", ">", "<=", ">=", "==", "!="), 4),
    **{"shl": 5, "shr": 5, "+": 6, "-": 6, "*": 7, "/": 7, "mod": 7, "^": 8},
}
PYTHON = {"xor": "^", "and": "&", "or": "|"}
VALUES = dict(a=7, bb=300, c3=65000, total=0)
SIGNED = dict(low=-5, far=-32768)


def with_sign(n):
    return n - 65536 if n > 32767 else n


def work_out(op, x, y, sign):
    """The value of x op y, as the language defines it."""
    if op == "^":
        return pow(x, y, 65536)
    if op in ("shl", "shr") and y > 15:
        return 65535 if op == "shr" and sign and x > 32767 else 0
    if op == "shl":
        return x << y & 65535
    if sign:
        x, y = with_sign(x), y if op == "shr" else with_sign(y)
    if op == "shr":
        return x >> y & 65535
    if op in ("/", "mod"):
        quotient = abs(x) // abs(y)
        quotient = quotient if (x < 0) == (y < 0) else -quotient
        return (quotient if op == "/" else x - quotient * y) & 65535
    return int(eval(f"{x} {PYTHON.get(op, op)} {y}")) & 65535


def play(*parts):
    keys = b"".join(p if isinstance(p, bytes) else bytes(contacts(p)) for p in parts)
    out, _, stats, _ = session(keys)
    assert stats["depth"] <= 16
    return out.replace("\r", "").rstrip("\n")


class Random:
    def __init__(self, seed, sign=False):
        self.rng = random.Random(seed)
        self.sign = sign

    def atom(self):
        if self.sign and self.rng.random() < 0.4:
            name = self.rng.choice(list(SIGNED))
            return name, SIGNED[name] & 65535
        if self.rng.random() < 0.5:
            name = self.rng.choice(list(VALUES))
            return name, VALUES[name]
        n = self.rng.choice([0, 1, 5, 95, 96, 200, 255, 256, 999, 65535])
        return str(n), n

    def operand(self, depth):
        kind = self.rng.random()
        if depth and kind < 0.4:
            text, value = self.expression(depth - 1)
            return f"({text})", value
        text, value = self.atom()
        if self.sign and kind > 0.92:
            n = with_sign(value)
            if self.rng.random() < 0.5:
                return f"integer({text})", value
            return f"abs({text})", abs(n) & 65535
        if self.sign and kind > 0.86:
            return "-" + text, -value & 65535
        return ("not " + text, int(not value)) if kind > 0.8 else (text, value)

    def expression(self, depth=2):
        items, ops = [self.operand(depth)], []
        for _ in range(self.rng.randint(0, 4)):
            op = self.rng.choice(list(PRECEDENCE))
            right = {"/": ("7", 7), "mod": ("7", 7), "shl": ("3", 3)}.get(op)
            right = ("5", 5) if op == "^" else ("4", 4) if op == "shr" else right
            ops.append(op)
            items.append(right or self.operand(depth))
        text = items[0][0] + "".join(
            f" {op} {t}" for op, (t, _) in zip(ops, items[1:], strict=True)
        )
        values = [v for _, v in items]
        for level in range(8, 0, -1):
            i = 0
            while i < len(ops):
                if PRECEDENCE[ops[i]] != level:
                    i += 1
                    continue
                op = ops.pop(i)
                x, y = values[i], values.pop(i + 1)
                values[i] = work_out(op, x, y, self.sign)
        return text, values[0]

    def line(self):
        pick = self.rng.randrange
        name = self.rng.choice([*VALUES, f"Q{'XYZUVW'[pick(6)]}{pick(8)}"]).upper()
        return self.rng.choice(
            [
                f"{name} = {pick(65536)}",
                f"{name} += {pick(9)}",
                f'PRINT "{"ABC " * (pick(19) + 1)}", {name}',
                "BREAK",
                f"IF {name} < 5",
                f"FOR {name} = 1 TO {pick(300)}",
                "END",
                f"PUT {pick(99)}, 5",
                f'TABLE T{pick(9)} = 1, "#. {name}", {pick(256)}',
                f"{name} = {name} * ({name} + 1)",
            ]
        )


class ResidentRom(unittest.TestCase):
    def check(self, want, *parts):
        with self.subTest(parts[0][:60]):
            self.assertEqual(play(*parts), want)

    def runs(self, want, text):
        self.check(want, text + "\n<RUN>")

    def test_blocks(self):
        self.runs("1\n2\n3", "for i = 1 to 3\nprint i\nend")
        self.runs("9", "for i = 5 to 3\nprint i\nend\nprint 9")
        self.runs(
            "1245",
            "for i = 1 to 9\nif i == 3\ncontinue\nend\nif i == 6\nbreak\nend\n"
            "write i\nend",
        )
        self.runs("54321", "n = 5\nwhile n > 0\nwrite n\nn -= 1\nend")
        self.runs(
            "6", "repeat\nn += 3\nif n == 6\ncontinue\nend\nuntil n >= 6\nprint n"
        )
        for value, want in ((1, "ONE"), (2, "TWO"), (3, "3+"), (0, "NO")):
            self.runs(
                want,
                f'x = {value}\nif x == 1\nprint "ONE"\nelse if x == 2\nprint "TWO"\n'
                'else if x > 2\nprint "3+"\nelse\nprint "NO"\nend',
            )

    def test_procedures(self):
        self.runs(
            "300+1=301\n9+2=11\n2+9=11",
            'proc add(a, b: byte)\nword s\ns = a + b\nprint a,"+",b,"=",s\nend\n'
            "add(300, 257)\nx = 2\ny = 9\nadd(y, x)\nadd(b, a)",
        )
        self.runs(
            "7\n8",
            "proc p()\nif q\nreturn\nend\nprint 7\nend\np()\nq = 1\ncall p()\nprint 8",
        )
        self.runs("?10 2", "proc a()\na()\nend\na()")
        self.check("7\n8", "proc show(x)\nprint x\nend\n?show(7)\n?show(8)")

    def test_data(self):
        self.runs(
            "1060 0",
            "byte x[256]\nword y[5]\nbyte z[3]\nx[0] = 7\nx[255] = 300\n"
            'y[4] = 1000\nz[2] = 9\nprint x[0] + x[255] + y[4] + z[2], " ", z[0]',
        )
        self.runs(
            "8 4900 3",
            "byte a[5]\nword w[5]\na[2] = 5\na[2] += 259\nw[1] = 7\nw[1] *= 700\n"
            'a[4] = 10\na[4] -= 1\na[4] /= 3\nprint a[2], " ", w[1], " ", a[4]',
        )
        self.check(
            "  1 A[2] += 1\n  2 A[A[1] + 1] *= 5",
            "byte a[9]\na[2] += 1\na[a[1] + 1] *= 5\n1\n<LIST>",
        )
        self.runs("?7 2", "byte z[3]\nz[3] += 1")
        self.runs("?7 2", "byte z[3]\nz[3] = 1")
        self.runs("?7 2", "word z[3]\nprint z[3]")
        self.runs("?4 13", "\n".join(f"byte {c}[256]" for c in "abcdefghijklmn"))
        self.runs("AB95", 'table t = 5, "AB", 9\nput t[1 : 2]\nprint t[3], t[0]')

    def test_arrays_stay_clear_of_a_full_page(self):
        for ones in range(5):
            for lines in range(40, 50):
                text = "x = 1" + " + 1" * ones + "\nx = 1" * lines
                self.runs("5 77", text + '\nbyte a[256]\na[1] = 5\nprint a[1], " ", 77')

    def test_text(self):
        self.runs("ABC H", 'put 65, "BC ", 72')
        self.runs("   5 7\nA,B  1.", 'print 5 : 4, 7 : 2\nprint "A,B", 1 : 3, "."')

    def test_keys(self):
        enter = bytes([81])
        self.check(
            "12345\n12345", "input n\nprint n\n<RUN>", bytes([1, 2, 3, 4, 5]) + enter
        )
        self.check("1?3 1", "input n\n<RUN>", bytes([1, 44]) + enter)
        self.check("44", "key n\nprint n\n<RUN>", bytes([44]))
        self.check(
            "Д!2\nne\nne",
            "byte a[4]\ninput a[1 : 2]\nput a[1 : 2]\n<RUN>",
            bytes([KEYS["Д"], 94]),
            "<CONTINUE>",
            bytes(KEYS[c] for c in "НЕ") + enter,
        )
        self.check(
            "!1\n44", "key n\nprint n\n<RUN>", bytes([94]), "<CONTINUE>", bytes([44])
        )
        self.check("255", "poll n\nprint n\n<RUN>")

    def test_a_key_pressed_while_drawing_is_kept(self):
        program = (
            'for i = 1 to 3\nput "0123456789012345678901234567890123456789"\n'
            "at 10, 20\nend\npoll k\nput k\n<RUN>"
        )
        for milliseconds in range(6, 15):
            with self.subTest(milliseconds):
                self.assertIn("\tJ", play(program, after(milliseconds, bytes([74]))))

    def test_wait_lasts_as_long_as_it_says(self):
        for milliseconds in (100, 2000):
            events = session(f"wait {milliseconds}\nput 65\n<RUN>")[3]
            took = (events["D"][-1][1] - events["K"][-1][1]) / 10000
            self.assertAlmostEqual(took, milliseconds, delta=4 + milliseconds / 100)

    def test_random_stays_below_its_limit(self):
        values = play("for i = 1 to 200\nprint random(6)\nend\n<RUN>").split()
        self.assertEqual(set(values), set("012345"))

    def test_debugging(self):
        self.check(
            "!1\n!2\n1\n!3\n2",
            "n = 1\nprint n\nprint 2\n<STEP><STEP><STEP><CONTINUE>",
        )
        self.check(
            "  1 N = 1\n  2 *PRINT N\n!2\n1\n1\n77",
            "n = 1\nprint n\n<BREAK> 2\n<LIST><RUN>",
            "= n\n<CONTINUE>\n= 77",
        )
        self.check("7", "a = 1\n?a = 7\n= a")

    def test_errors_name_the_line(self):
        self.runs("?5 1", "end")
        self.runs("?5 2", "x = 1\nbreak")
        self.runs("?11 1", "print 7 / 0")
        self.check("?1 0", "= +")
        self.check("?3 0", "= 70000")
        self.check("?2 0", "= " + "1 + " * 130 + "1")
        self.check("?7 2", "byte x[5]\nx = 1")
        self.check("?12 2", "word a\nbyte a")

    def test_unused_names_make_room(self):
        many = "".join(f"nm{i + 100} = {i}\n" for i in range(34))
        gone = "1\n" * 30
        fresh = "\n".join(f"zz{i + 100} = {i}" for i in range(25))
        lines = play(many + gone + fresh + "\n<LIST>").split("\n")
        self.assertNotIn("?", "".join(lines))
        self.assertEqual(lines[-1].split()[1:], ["ZZ124", "=", "24"])

    def test_random_expressions(self):
        setup = "".join(f"?{k} = {v}\n" for k, v in VALUES.items())
        for sign in (False, True):
            source = Random(1, sign)
            cases = [source.expression() for _ in range(250)]
            cases = [c for c in cases if len(c[0]) < 90]
            rows = "".join(f"= {text}\n" for text, _ in cases)
            if sign:
                # The last term gives each expression a sign and changes nothing.
                rows = "".join(f"= integer(0) + ({text})\n" for text, _ in cases)
                cases = [(t, with_sign(v)) for t, v in cases]
            # Integers are declared by lines, whose values RUN sets.
            lines = "".join(f"integer {k} = {v}\n" for k, v in SIGNED.items())
            got = play(lines + "<RUN>" + setup + rows).split()
            for (text, value), out in zip(cases, got, strict=True):
                self.assertEqual(str(value), out, text)

    def test_circuit(self):
        # replay() compares two circuit models with the fast model.
        for text in (EDIT, PARTS):
            self.assertGreater(replay(text), 0)

    def test_examples(self):
        # verify() compares the typed program with the compiled one.
        for name in EXAMPLES:
            with self.subTest(name):
                self.assertGreater(verify(name)["stored"], 0)

    def test_every_operator_at_the_edges(self):
        edges = [0, 1, 2, 7, 8, 15, 16, 127, 128, 254, 255, 256, 257, 300, 999]
        edges += [4095, 32767, 32768, 65279, 65280, 65535]
        for op in PRECEDENCE:
            pairs = [(a, b) for a in edges for b in edges]
            if op in ("/", "mod"):
                pairs = [(a, b) for a, b in pairs if b]
            if op == "^":
                pairs = [(a, b) for a, b in pairs if b < 32768]
            for sign in (False, True):
                want = [work_out(op, a, b, sign) for a, b in pairs]
                want = [str(with_sign(n) if sign else n) for n in want]
                form = "= integer({}) {} {}\n" if sign else "= {} {} {}\n"
                for i in range(0, len(pairs), 200):
                    rows = "".join(form.format(a, op, b) for a, b in pairs[i : i + 200])
                    self.assertEqual(play(rows).split(), want[i : i + 200], (op, sign))

    def test_signs(self):
        head = "integer a = -7\ninteger s[3]\n"
        for want, line in (
            ("-7", "print a"),
            ("-7", "print a : 1"),
            ("   -7", "print a : 5"),
            ("65529", "w = a\nprint w"),
            ("-3 -1", 'print a / 2, " ", a mod 2'),
            ("1 0", 'print a < 3, " ", a > 3'),
            ("-4", "print a shr 1"),
            ("7", "print abs(a)"),
            ("-32768", "print abs(-32768)"),
            ("-3", "a /= 2\nprint a"),
            ("-4", "s[1] = -9\ns[1] /= 2\nprint s[1]"),
            ("65534", "print 3 - 5"),
            ("-2", "print integer(3 - 5)"),
            # An index does not give its element a sign.
            ("40000", "a = 1\nword w[3]\nw[a] = 40000\nprint w[a]"),
            ("-2-101", "for a = -2 to 1\nwrite a\nend"),
            ("?3 3", "a = 2 ^ a"),
        ):
            self.runs(want, head + line)

    def test_parts_of_text(self):
        head = 'byte t[8]\nt[0] = "AB  -42 "\n'
        for want, line in (
            ("101", 'print t[0 : 2] == "AB", t[0 : 2] != "AB", t[0 : 4] == "AB"'),
            ("001", 'print t[0 : 2] == "ABC", t[0 : 1] == "", t[2 : 2] == ""'),
            ("10", "print t[2 : 1] == t[3 : 1], t[0 : 2] == t[1 : 2]"),
            ("-41", "print 1 + integer(number(t[2 : 6]))"),
            ("4", "print number(t[5 : 1])"),
            ("?3 3", "print number(t[0 : 4])"),
            ("?3 3", "print number(t[2 : 2])"),
            ("?3 3", "print number(t[4 : 1])"),
            ("AB   7", "t[2 : 4] = 7\nput t[0 : 6]"),
            ("AB-123", "t[2 : 4] = -123\nput t[0 : 6]"),
            ("?3 3", "t[2 : 4] = 12345"),
            ("?3 3", "t[2 : 4] = -1234"),
            ("?7 3", 'print t[7 : 2] == "A"'),
        ):
            self.runs(want, head + line)

    def test_a_listing_can_be_typed_again(self):
        text = """INTEGER A = -5
BYTE T[8]
INTEGER S[4]
A /= 2 ^ A
S[A MOD 2] /= A SHR 1
T[A : 2] = ABS(A) - 1
PROC F(X: INTEGER, Y: BYTE, Z)
PRINT INTEGER(X) / 2 : 5, X < Y OR (Z <= A) + RANDOM(3 / A), -X
END
IF 1 OR T[0 : 2] == "A " AND T[0 : A / 2] != T[2 : 2] OR A < 1
INPUT A
END
FOR A = -1 TO NUMBER(T[0 : 3]) >= A * (3 - A MOD 4)"""
        listing = listing_text(play(text + "\n<LIST>"))
        self.assertEqual([r.strip() for r in listing.split("\n")], text.split("\n"))

    def test_random_edits(self):
        for seed in range(6):
            source, model, keys = Random(seed), [], []
            for _ in range(90):
                line, n, act = source.line(), len(model), source.rng.random()
                if not n or act < 0.55:
                    model.append(line)
                    keys.append(line)
                    continue
                i = source.rng.randrange(n)
                if act < 0.7:
                    model.insert(i + 1, line)
                    keys.append(f"{i + 1}+{line}")
                elif act < 0.85:
                    model[i] = line
                    keys.append(f"{i + 1} {line}")
                else:
                    del model[i]
                    keys.append(str(i + 1))
            listing = play("\n".join(keys) + "\n<LIST>")
            lines = [re.sub(r"^ *\d+ +", "", x) for x in listing.split("\n")]
            self.assertEqual(lines, model, seed)
            # LIST prints what can be typed again.
            self.assertEqual(play(listing_text(listing) + "\n<LIST>"), listing)

    def test_commands_after_an_edit(self):
        """A command does not write where a procedure was before the edit."""
        text = "proc show\nprint 7\nend\nshow()\nb = 1000\nc = 2000\n<RUN>\n"
        for edit in ("0+a += 1000\n", "1\n1\n1\n1\n", "4+a = 5\n"):
            listing = play(text + edit + "<LIST>").removeprefix("7\n")
            with_command = play(text + edit + "? print 5\n<LIST>")
            self.assertEqual(with_command.removeprefix("7\n5\n"), listing, edit)

    def test_new_variables_are_zero(self):
        self.assertEqual(
            play("? print q\n? q = 7\n? print q\n<ERASE>\n? print w\n"), "0\n7\n0"
        )

    def test_common_examples(self):
        want = dict(checksum="128", gcd="17", sum="210", multiply=None)
        for name, value in want.items():
            text = Path(f"examples/fast/common/{name}.fi").read_text()
            out = play(text + "\n<RUN>")
            if value:
                self.assertEqual(out, value, name)
            self.assertNotIn("?", out)


def listing_text(listing):
    return "\n".join(re.sub(r"^ *\d+ +", "", x) for x in listing.split("\n"))


if __name__ == "__main__":
    unittest.main()
