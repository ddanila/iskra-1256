"""Run generated machine code, including all pairs of byte operands."""

import operator
import random
import unittest

from tools.assembler import assemble
from tools.fast.compiler import Compiler
from tools.fast.runtime import run, execute, ADDR
from tools.fast.bench import CASES, EX, oracle


class Fast(unittest.TestCase):
    def check(self, src, args, want):
        for opt in range(3):
            c = Compiler(src, opt)
            self.assertEqual(run(c, args)[0]["result"], want, (opt, args, src))

    def test_examples(self):
        for name, cases in CASES.items():
            for opt in range(3):
                c = Compiler((EX / f"{name}.fast").read_text(), opt)
                for args in cases:
                    ram = bytearray(4096)
                    data = random.Random(42).randbytes(256)
                    if name in ("checksum", "copy", "bubble"):
                        ram[256:512] = data
                    stats, after, _ = run(c, args, ram)
                    value = stats["result"]
                    if name == "bubble":
                        value = list(after[256 : 256 + args[0]])
                    if name == "copy":
                        value = list(after[512:768])
                    self.assertEqual(value, oracle(name, args, data), (name, opt, args))
                    if name == "checksum" and opt == 2:
                        # Time just the loop, first entry to branch fall-through.
                        pc = next(i for i in c.mapping if c.data[i] == 0x2E)
                        start = c.data[pc + 1] + (pc & 0x3F00)
                        self.assertLessEqual(pc + 2 - start, 7)
                        ram[256:512] = data
                        timing, _, _ = execute(c.data, c.kind, ram, start, pc + 2)
                        self.assertLessEqual(timing["ticks"], 256 * 148)

    def test_byte_pairs(self):
        ops = {
            "+": operator.add,
            "-": operator.sub,
            "*": operator.mul,
            "==": operator.eq,
            "!=": operator.ne,
            "<": operator.lt,
            ">": operator.gt,
            "<=": operator.le,
            ">=": operator.ge,
            "and": operator.and_,
            "or": operator.or_,
            "xor": operator.xor,
            "/": operator.floordiv,
            "mod": operator.mod,
        }
        src = "".join(f"byte out{i}[256]\n" for i in range(len(ops)))
        src += "proc main(a: byte)\nfor b = 255 downto 0\n"
        for i, op in enumerate(ops):
            if op == "/":
                src += "if b != 0\n"
            src += f"out{i}[b] = a {op} b\n"
        c = Compiler(src + "end\nend\nend")
        for a in range(256):
            _, ram, _ = run(c, [a])
            for i, (op, fn) in enumerate(ops.items(), 1):
                expected = bytes(
                    fn(a, b) & 255 if b or op not in ("/", "mod") else 0
                    for b in range(256)
                )
                self.assertEqual(ram[i * 256 : (i + 1) * 256], expected, (a, op))

    def test_words(self):
        rng = random.Random(1256)
        for op, fn in [
            ("+", operator.add),
            ("-", operator.sub),
            ("*", operator.mul),
            ("/", operator.floordiv),
            ("mod", operator.mod),
            ("xor", operator.xor),
            ("shl", operator.lshift),
            ("shr", operator.rshift),
            ("<", operator.lt),
            (">=", operator.ge),
            ("==", operator.eq),
            ("!=", operator.ne),
        ]:
            for opt in (0, 2):
                c = Compiler(
                    f"proc main(x: word, y: word): word\nreturn x {op} y\nend", opt
                )
                for x, y in [
                    (65535, 1),
                    (255, 255),
                    (256, 256),
                    (1, 256),
                    (0, 1),
                    *(
                        (rng.randrange(65536), rng.randrange(1, 65536))
                        for _ in range(5)
                    ),
                ]:
                    if op in ("shl", "shr"):
                        y %= 18
                    self.assertEqual(
                        run(c, [x, y])[0]["result"], fn(x, y) & 65535, (op, x, y, opt)
                    )

    def test_constant_shifts(self):
        # Every distance, into a new variable and into the one shifted.
        for typ, bits in (("byte", 8), ("word", 16)):
            for op, fn in (("shl", operator.lshift), ("shr", operator.rshift)):
                for n in range(bits + 2):
                    c = Compiler(
                        f"proc main(x: {typ}): word\n{typ} y = x {op} {n}\n"
                        f"x = x {op} {n}\nif x != y\nreturn 1\nend\nreturn x\nend"
                    )
                    for x in (1 << bits - 1 | 1, 0xA5C3 >> 16 - bits, (1 << bits) - 1):
                        got = run(c, [x])[0]["result"]
                        self.assertEqual(got, fn(x, n) & (1 << bits) - 1, (op, n, x))

    def test_restart(self):
        # The Reset key enters at 0100 and must reach the start at 0000.
        code = bytes(assemble("ANDI 0\nDISPATCH 0\n.byte 0")[0][:5])
        long = "\n".join(["x += x / 7"] * 40)
        for body in ("x += 1", long):
            c = Compiler(f"proc main(x: word): word\n{body}\nreturn x\nend")
            self.assertEqual(bytes(c.data[256:261]), code)
            self.assertTrue(all(c.kind[256:261]))

    def test_restart_statement(self):
        """RESTART starts the program again and keeps RAM, as the Reset key does."""
        src = """byte cells[256]
proc main(): byte
    byte n = cells[7]
    if n == 3
        return n
    end
    cells[7] = n + 1
    restart
end"""
        self.check(src, [], 3)

    def test_words_in_comments(self):
        # A page statement rules out some optimizations. The word alone does not.
        def size(note):
            src = f"""proc twice(x: byte): byte
return x + x
end
proc main(x: byte): byte {note}
byte code = 1
while x > 0
x -= 1
code += twice(x)
end
return code
end"""
            c = Compiler(src)
            return c.safe, sum(map(bool, c.kind))

        plain = size("// one leaf")
        self.assertTrue(plain[0])
        for note in ("// one page", '// asm "peek poke', "// restart"):
            self.assertEqual(size(note), plain)
        self.assertFalse(Compiler("byte a[256]\nproc main()\npage p = a\np[1] = 2\nend").safe)

    def test_constant_bound(self):
        # A comparison of two constants used to stop the compiler.
        src = "const low = 5\nproc main(): byte\nif low < 9\nreturn 1\nend\nreturn 0\nend"
        self.check(src, [], 1)

    def test_calls(self):
        self.check(
            """const n = 3
proc inc(x: byte): byte
    return x + 1
end
proc triple(x: byte): byte
    return x * n
end
proc main(x: byte): byte
    return triple(inc(x)) + inc(inc(x))
end""",
            [7],
            33,
        )
        self.check(
            """byte buf[256]
proc sum(p: page): byte
    byte total = 0
    for i = 255 downto 0
        total += p[i]
    end
    return total
end
proc main(): byte
    poke(256, 21)
    buf[255] = peek(256)
    return sum(buf)
end""",
            [],
            42,
        )

    def test_bounds(self):
        self.check(
            """proc main(): word
word n = 0
for i = 0 to 255
 n += 1
end
for j = 0 downto 1
 n += 1
end
repeat
 n -= 1
until n == 250
return n
end""",
            [],
            250,
        )
        self.check(
            "proc main(): byte\nbyte x = 1\n" + "x += 1\n" * 80 + "return x\nend",
            [],
            81,
        )
        self.check(
            "proc main(): byte\n"
            + "".join(f"byte v{i} = {i}\n" for i in range(40))
            + "return v39 - v38\nend",
            [],
            1,
        )

    def test_far(self):
        src = (
            "proc twice(x: byte): byte\nreturn x + x\nend\nproc main(x: byte): byte\nif x > 0\n"
            + "x += 1\n" * 4200
            + "end\nreturn twice(x)\nend"
        )
        c = Compiler(src)
        for n in (0, 1):
            self.assertEqual(run(c, [n])[0]["result"], (n + 4200) * 2 % 256 if n else 0)

    def test_errors(self):
        for body in [
            "return 65536",
            "return 300",
            "return y",
            "return 1 / 0",
            "return main()",
            "byte a[257]\nreturn 1",
            "byte x\nbyte x\nreturn 1",
            "return 3 +",
            "return poke(256,1)",
            "return 1\nend\nend",
        ]:
            with self.assertRaisesRegex(ValueError, "line"):
                Compiler("proc main(): byte\n" + body + "\nend")
        with self.assertRaisesRegex(ValueError, "division by zero"):
            run(Compiler("proc main(x: byte): byte\nreturn 5 / x\nend"), [0])

    def test_circuit(self):
        from tools.circuit_library import window

        for expression, expected in [("x + 5", 12), ("x * 9", 63)]:
            c = Compiler(f"proc main(): byte\nbyte x = 7\nreturn {expression}\nend")
            stats, _, _ = run(c)
            rows = window(
                bytes(c.data + c.kind), 1, stats["instructions"] + 1, trainer=False
            )
            reg = ADDR[c.frames["main"]["result"][0]]
            self.assertTrue(
                any(
                    r[0] == b"w" and int(r[2], 16) == reg and int(r[3], 16) == expected
                    for r in rows
                )
            )

    def test_table_and_reduction(self):
        src = "proc main(a: byte): byte\nreturn (a and 15) * 13\nend"
        c = Compiler(src)
        for i in range(16):
            self.assertEqual(run(c, [240 + i])[0]["result"], i * 13)
        self.check(
            "proc main(): byte\nbyte s = 0\nfor i = 0 to 10\ns += i\nend\nreturn s + i\nend",
            [],
            65,
        )

    def test_depth(self):
        for depth in (16, 17):
            src = "proc main(): byte\nreturn p0()\nend\n"
            src += "".join(
                f"proc p{i}(): byte\nreturn p{i + 1}() + 1\nend\n"
                for i in range(depth - 1)
            )
            src += f"proc p{depth - 1}(): byte\nreturn 1\nend"
            if depth == 16:
                self.check(src, [], 16)
            else:
                with self.assertRaisesRegex(ValueError, "depth"):
                    Compiler(src)

    def test_inline_assembly(self):
        self.check(
            "proc main(a: byte): byte\nasm ADDI 23 | ST B0\nreturn a\nend", [1], 23
        )

    def test_side_effects(self):
        self.check(
            """byte x = 5
proc change(): byte
    x = 7
    return 3
end
proc main(): byte
    return x + change()
end""",
            [],
            8,
        )
        self.check(
            """proc main(): byte
    asm ADDI 23
    byte x = xchg(5)
    bool ready = poll()
    if ready
        return 2
    end
    return x
end""",
            [],
            0,
        )

    def test_cross_bank_call(self):
        src = (
            "proc offset(x: byte): byte\nreturn x * 7\nend\n"
            "proc main(x: byte): byte\nbyte result = offset(x)\n"
            + "x += 1\n" * 4200
            + "return result\nend"
        )
        c = Compiler(src)
        self.assertGreaterEqual(c.symbols["FN_OFFSET"], 8192)
        self.assertEqual(run(c, [17])[0]["result"], 119)
