"""ROM tables: shared copies, signed values, layout and bounds."""

import unittest

from tools.fast.compiler import Compiler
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

    def test_errors(self):
        for body, message in [
            ("table t = 1,-2", "name: sbyte"),
            ("table t: sbyte = 1,128", "outside -128..127"),
            ("table t = 1,256", "outside 0..255"),
            ("table t = 1,x", "expected a number"),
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
