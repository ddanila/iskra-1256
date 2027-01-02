"""ROM tables: shared copies, signed values, layout and bounds."""

import unittest

from tools.fast.compiler import Compiler
from tools.fast.layout import render
from tools.fast.runtime import run


def rows(values, width=16):
    return ",\n    ".join(
        ", ".join(map(str, values[i : i + width])) for i in range(0, len(values), width)
    )


class Tables(unittest.TestCase):
    def check(self, src, want, args=()):
        for opt in range(3):
            c = Compiler(src, opt)
            self.assertEqual(run(c, list(args))[0]["result"], want, (opt, src))
        return c

    def test_shared(self):
        # Every read site used to carry its own copy.
        values = [(i * 7 + 3) & 255 for i in range(200)]
        reads = "\n".join("s += t[(a + %d) and 127]" % i for i in range(6))
        src = f"table t = {rows(values)}\nproc main(a: byte): byte\nbyte s = 0\n{reads}\nreturn s\nend"
        want = sum(values[(9 + i) & 127] for i in range(6)) & 255
        c = self.check(src, want, [9])
        self.assertEqual(bytes(c.data).count(bytes(values)), 1)
        self.assertIn("shared table", c.decisions)

    def test_short_tables_stay_inline(self):
        src = "table t = 5,6\nproc main(a: byte): byte\nreturn t[a] + t[1 - a]\nend"
        self.assertNotIn("shared table", self.check(src, 11, [1]).decisions)

    def test_index_is_evaluated_once(self):
        # An index that calls a procedure used to call it twice.
        for values in ([4, 5, 6, 7], list(range(4, 44))):
            src = f"""table t = {rows(values)}
byte calls = 0
proc next(): byte
    calls += 1
    return calls
end
proc main(): word
    byte a = t[next() and 3]
    byte b = t[next()]
    return word(a) * 256 + word(b * 16 + calls)
end"""
            self.check(src, 5 * 256 + 6 * 16 + 2)

    def test_every_index_and_bank(self):
        # Forty tables fill more than one bank of 8 KiB.
        tables = {
            f"t{k}": [(i * (2 * k + 1)) & 255 for i in range(224)] for k in range(40)
        }
        text = "\n".join(f"table {k} = {rows(v)}" for k, v in tables.items())
        text += "\nproc main(i: byte): byte\nbyte s = 0\n"
        text += "\n".join(f"s += {k}[i]\ns -= {k}[223 - i]" for k in tables)
        c = Compiler(text + "\nreturn s\nend")
        self.assertTrue("    BANK\n" in c.source)
        for i in (0, 1, 100, 222, 223):
            want = 0
            for v in tables.values():
                want = (want + v[i] - v[223 - i]) & 255
            self.assertEqual(run(c, [i])[0]["result"], want, i)

    def test_signed(self):
        src = """table step: sbyte = -21, -0x13,
    // The knight moves of a 10 by 12 board.
    -12, -8,

    8, 12, 19, 21
proc main(i: byte): integer
    integer total = 100
    total += step[i]
    if step[i] < 0
        total += 1000
    end
    return total + step[7]
end"""
        for i, n in enumerate((-21, -19, -12, -8, 8, 12, 19, 21)):
            self.check(src, 121 + n + 1000 * (n < 0), [i])
        self.check(
            "table s: sbyte = -21, 8\nproc main(i: byte): byte\nreturn 55 + byte(s[i])\nend",
            34,
            [0],
        )

    def test_local_and_nested(self):
        values = list(range(1, 41))
        src = f"""proc f(i: byte): byte
    table t = {rows(values)}
    return t[t[i]] + t[i]
end
proc main(i: byte): byte
    table u = {rows(values[::-1])}
    return f(i) + u[i] + u[i + 1]
end"""
        self.check(src, values[values[3]] + values[3] + 37 + 36, [3])

    def test_long(self):
        # Every page and both sides of every page border.
        values = [(i * 37 + i // 256) & 255 for i in range(1100)]
        src = f"""table t = {rows(values)}
proc main(i: word): word
    byte near = byte(i)
    return t[i] + (word(t[near]) shl 8)
end"""
        c = Compiler(src)
        self.assertIn("long table", c.decisions)
        for i in (0, 1, 247, 248, 249, 255, 256, 495, 496, 511, 743, 744, 1023, 1099):
            want = values[i] + 256 * values[i & 255]
            self.assertEqual(run(c, [i])[0]["result"], want, i)
        for i in (1100, 65535):
            with self.assertRaises(ValueError):
                run(c, [i])
        self.check(src, values[800] + 256 * values[32], [800])
        for i in range(0, 1100, 7):
            self.assertEqual(run(c, [i])[0]["result"] & 255, values[i], i)

    def test_longest(self):
        # The routine and the data may lie in different banks.
        values = [(i * i) >> 5 & 255 for i in range(7936)]
        src = f"""table t = {rows(values)}
proc main(i: word): integer
    return 5 + integer(t[i]) - integer(t[2])
end"""
        c = Compiler(src)
        for i in (0, 255, 3967, 3968, 7687, 7688, 7935):
            self.assertEqual(run(c, [i])[0]["result"], 5 + values[i] - values[2], i)

    def test_gaps(self):
        # Table routines fill the ends of the pages that the code leaves.
        tables = "\n".join(f"table t{k} = {rows([k + 1] * (90 if k > 5 else 150))}" for k in range(12))
        code = "\n".join(
            f"if a == {k}\nb = t{k}[a] * 201 + t{k}[b and 63]\nend" for k in range(12)
        )
        c = Compiler(
            f"{tables}\nproc main(a: byte): byte\nbyte b = 1\n{code}\n{code}\nreturn b\nend"
        )
        filled = render(c.groups)[0].count(".org")
        for g in c.groups:
            g.loose = False
        self.assertLess(filled, render(c.groups)[0].count(".org"))
        for k in range(12):
            self.assertEqual(run(c, [k])[0]["result"], (k + 1) * 202 & 255)

    def test_parameters(self):
        """One procedure reads several tables, and hands one over to another."""
        src = """table a = 1, 2, 3, 4
table b = 10, 20, 30
table c = "XYZ"
proc pick(t: table, i: byte): byte
    return t[i]
end
proc total(last: byte, t: table): word
    word sum = 0
    for i = 0 to last
        sum += pick(t, i) * 2 + t[i]
    end
    return sum
end
proc main(n: byte): word
    return total(3, a) + total(2, b) + pick(c, n) + a[n] * 1000
end"""
        self.check(src, 30 + 180 + ord("Y") + 2000, [1])
        # The parameter can go on with another table.
        src = """table a = 1, 2
table b = 30, 40
proc pick(t: table, i: byte): byte
    byte x = t[i]
    t = b
    return x + t[i]
end
proc main(i: byte): byte
    return pick(a, i)
end"""
        self.check(src, 42, [1])

    def test_many_as_parameters(self):
        tables = {f"t{k}": [(i * (2 * k + 1)) & 255 for i in range(224)] for k in range(40)}
        text = "\n".join(f"table {k} = {rows(v)}" for k, v in tables.items())
        text += "\nproc both(t: table, i: byte): byte\nreturn t[i] - t[223 - i]\nend"
        text += "\nproc main(i: byte): byte\nbyte s = 0\n"
        text += "\n".join(f"s += both({k}, i)" for k in tables)
        for i in (0, 1, 100, 223):
            want = sum(v[i] - v[223 - i] for v in tables.values()) & 255
            self.check(text + "\nreturn s\nend", want, [i])

    def test_wrong_parameters(self):
        start = "table a = 1, 2\ntable s: sbyte = 1, 2\nbyte b[4]\n"
        start += f"table long_ = {rows([1] * 230)}\nproc pick(t: table): byte\n"
        for body, call, message in [
            ("return t[0]", "b", "expected a table of bytes"),
            ("return t[0]", "s", "expected a table of bytes"),
            ("return t[0]", "3", "expected a table of bytes"),
            ("return t[0]", "long_", "up to 224 bytes"),
            ("return t", "a", "requires field or index"),
            ("t[0] = 1\nreturn 1", "a", "expected array or page"),
            ("t = 1\nreturn 1", "a", "expected a table of bytes"),
        ]:
            src = f"{start}{body}\nend\nproc main(): byte\nreturn pick({call})\nend"
            with self.subTest(src), self.assertRaisesRegex(ValueError, message):
                Compiler(src)
        for src in ("proc main(t: table)\nend", "proc f(): table\nend"):
            with self.subTest(src), self.assertRaises(ValueError):
                Compiler(src)

    def test_text(self):
        src = """// Two texts, and a comment sign inside one of them.
table t = "ИСКРА, http://A", 0, // the end
    "Ъ", 7
proc main(i: byte): byte
    return t[i]
end"""
        want = [105, 115, 107, 114, 97, 44, 32, 104 - 32, 84, 84, 80, 58, 47, 47, 65, 0]
        src = src.replace("http", "HTTP")
        for i, n in enumerate([*want, 95, 7]):
            self.check(src, n, [i])

    def test_errors(self):
        for body, message in [
            ("table t = 1,-2", "name: sbyte"),
            ("table t: sbyte = 1,128", "outside -128..127"),
            ("table t = 1,256", "outside 0..255"),
            ("table t = 1,x", "expected a number"),
            ('table t = "Iskra"', "no character s"),
            ('table t = "A" "B"', "expected a number"),
            (f"table t = {rows([1] * 7937)}", "1..7936"),
            (f"table t = {rows([1] * 300)}\nbyte b = t[300]", "out of range"),
            ("table t = 1,\n", "got end"),
            ("table t = 1,2\nbyte b = t[2]", "index out of range"),
        ]:
            with self.subTest(body=body), self.assertRaisesRegex(ValueError, message):
                Compiler(f"proc main()\n{body}\nend")

    def test_error_lines(self):
        with self.assertRaisesRegex(ValueError, "line 4: "):
            Compiler("table t = 1,\n 2,\n 3\nproc main(\nend")


if __name__ == "__main__":
    unittest.main()
