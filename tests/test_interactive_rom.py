"""The resident ROM that stores a program once, driven from its keyboard."""

import random
import re
import unittest
from pathlib import Path

from tools.interactive.rom.machine import after, contacts, session

PRECEDENCE = {
    **{"or": 1, "xor": 2, "and": 3},
    **dict.fromkeys(("<", ">", "<=", ">=", "==", "!="), 4),
    **{"shl": 5, "+": 6, "-": 6, "*": 7, "/": 7, "mod": 7},
}
PYTHON = {"/": "//", "mod": "%", "xor": "^", "and": "&", "or": "|"}
VALUES = dict(a=7, bb=300, c3=65000, total=0)


def play(*parts):
    keys = b"".join(p if isinstance(p, bytes) else bytes(contacts(p)) for p in parts)
    out, _, stats, _ = session(keys)
    assert stats["depth"] <= 16
    return out.replace("\r", "").rstrip("\n")


class Random:
    def __init__(self, seed):
        self.rng = random.Random(seed)

    def atom(self):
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
        if kind > 0.9:
            return "-" + text, -value & 65535
        return ("not " + text, value ^ 65535) if kind > 0.8 else (text, value)

    def expression(self, depth=2):
        items, ops = [self.operand(depth)], []
        for _ in range(self.rng.randint(0, 4)):
            op = self.rng.choice(list(PRECEDENCE))
            right = {"/": ("7", 7), "mod": ("7", 7), "shl": ("3", 3)}.get(op)
            ops.append(op)
            items.append(right or self.operand(depth))
        text = items[0][0] + "".join(
            f" {op} {t}" for op, (t, _) in zip(ops, items[1:], strict=True)
        )
        values = [v for _, v in items]
        for level in range(7, 0, -1):
            i = 0
            while i < len(ops):
                if PRECEDENCE[ops[i]] != level:
                    i += 1
                    continue
                op = ops.pop(i)
                x, y = values[i], values.pop(i + 1)
                if op == "shl":
                    result = x << y
                else:
                    result = eval(f"int({x} {PYTHON.get(op, op)} {y})")
                values[i] = result & 65535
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
        self.runs("?7 2", "byte z[3]\nz[3] = 1")
        self.runs("?7 2", "word z[3]\nprint z[3]")
        self.runs("?4 13", "\n".join(f"byte {c}[256]" for c in "abcdefghijklmn"))
        self.runs("AB95", 'table t = 5, "AB", 9\nput t[1 : 2]\nprint t[3], t[0]')
        self.runs(
            "9007199254741063",
            "decimal b\ndec a = 9007199254740993\ndec c = 70\nbcdadd b, a, c\ndprint b",
        )

    def test_text(self):
        self.runs("ABC H", 'put 65, "BC ", 72')
        self.runs("   5 7\nA,B  1.", 'print 5 : 4, 7 : 2\nprint "A,B", 1 : 3, "."')

    def test_keys(self):
        enter = bytes([81])
        self.check("12345", "input n\nprint n\n<RUN>", bytes([1, 2, 3, 4, 5]) + enter)
        self.check("?3 1", "input n\n<RUN>", bytes([1, 44]) + enter)
        self.check("44", "key n\nprint n\n<RUN>", bytes([44]))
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
        source = Random(1)
        cases = [source.expression() for _ in range(250)]
        cases = [c for c in cases if len(c[0]) < 90]
        setup = "".join(f"?{k} = {v}\n" for k, v in VALUES.items())
        got = play(setup + "".join(f"= {text}\n" for text, _ in cases)).split()
        for (text, value), out in zip(cases, got, strict=True):
            self.assertEqual(str(value), out, text)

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
