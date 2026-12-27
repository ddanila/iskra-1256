"""Semantic, bytecode, electrical replay and keyboard checks."""

import unittest
from tools.interactive import circuit, demo
from tools.interactive.bytecode import ENGINES, layout, lower, verify
from tools.interactive.engine import rom
from tools.interactive.language import Program, OPS
from tools.interactive.profile import measure, run
from tools.fast.bench import EX
from tools.trainer import contacts


class Interactive(unittest.TestCase):
    def test_circuit(self):
        for e in ENGINES:
            with self.subTest(engine=e):
                circuit.replay(e, (EX / "sum.fast").read_text(), (5,), 15)

    def test_ops(self):
        for t, values in [("byte", (247, 3)), ("word", (53249, 5))]:
            for op in OPS:
                sign = {"=": "==", "<>": "!="}.get(op, op)
                p = Program(f"proc main(a: {t},b: {t}): {t}\nreturn a {sign} b\nend")
                for e in ("stack", "hybrid"):
                    with self.subTest(engine=e, op=op, t=t):
                        measure(p, e, p.memory(values))

    def test_decimal(self):
        for op in "+-":
            p = Program(
                f"proc main(a: decimal,b: decimal): decimal\nreturn a{op}b\nend"
            )
            for values in ((12345, 6789), (10**16 - 1, 1), (0, 1)):
                measure(p, "hybrid", p.memory(values))

    def test_fixed(self):
        for op in ("slt", "qmul", "norm"):
            p = Program(f"proc main(a: word,b: word): word\nreturn {op}(a,b)\nend")
            for args in (
                (0, 0),
                (8192, 0),
                (8192, 1),
                (65535, 4096),
                (32768, 32767),
                (65000, 61696),
            ):
                with self.subTest(op=op, args=args):
                    measure(p, "hybrid", p.memory(args))

    def test_procedures(self):
        p = Program("""proc twice(x: byte): byte
return x+x
end
proc main(n: byte): byte
byte acc=0
for i=1 to n
acc+=twice(twice(i))
end
return acc
end""")
        for e in ENGINES:
            for n in (0, 5):
                _, ram = measure(p, e, p.memory((n,)))
                self.assertEqual(ram[p.result + 256], 2 * n * (n + 1))

    def test_bad_programs(self):
        for bad in [
            "return a",
            "byte x=400",
            "return main()",
            "byte x=0\n" * 2,
            "".join(f"byte a{i}\n" for i in range(32)),
        ]:
            with self.assertRaises(ValueError):
                Program(f"proc main(): byte\n{bad}\nreturn 0\nend")
        with self.assertRaises(ValueError):
            lower(
                Program("proc main()\nbyte x=0\n" + "x+=1\n" * 60 + "end"), "register"
            )

    def test_verifier(self):
        spec = list(layout("stack"))
        push = [spec.index("push"), 160]
        for invalid in [
            [],
            [255],
            [spec.index("mov")],
            [spec.index("jump"), 1, 0],
            [spec.index("pop"), 160, 0],
            push * 33 + [0],
            push + [0],
            [spec.index("push"), 2, 0],
            [spec.index("read"), 160, 1, 160, 0],
        ]:
            with self.assertRaises(ValueError):
                verify(bytes(invalid), "stack")

    def test_divide_fault(self):
        p = Program("proc main(x: byte): byte\nreturn 3/x\nend")
        code, _ = lower(p, "hybrid")
        ram = p.memory((0,))
        ram[256 : 256 + len(code)] = code
        with self.assertRaisesRegex(ValueError, "arithmetic fault"):
            run(rom("hybrid"), ram)

    def test_devices(self):
        p = Program("proc main()\nbyte a=read_key()\nput(a+48)\nend")
        code, _ = lower(p, "hybrid")
        ram = p.memory()
        ram[256 : 256 + len(code)] = code
        _, _, events = run(rom("hybrid"), ram, keys=bytes(contacts("3")))
        self.assertEqual([x for x, t in events["D"]], [51])

    def test_keyboard(self):
        _, image = demo.build("hybrid")
        for keys, expected in [
            (demo.SESSION, ["1X=0", "2FI=1U20", "3X=X+I", "4E", "5WX)", "210", "465"]),
            (
                "1Y=8\n2Y=Y+Y\n3WRITE(Y)\n<RUN>1Y=5STOP<RUN><ERASE><RUN>",
                ["16", "16", "?"],
            ),
            ("1X=123\n2WRITE(X)\n<RUN>1X=42\n<RUN>", ["?", "42"]),
            ("1FORI=1UNTIL99\n2X=X+I\n3END\n4WRITE(X)\n<RUN>", ["4950"]),
            (demo.SESSION.split("<LIST>")[0] + "<RUN>STOP<RUN>", ["!", "210"]),
            ("1END\n2WRITE(X)\n<RUN>", ["?"]),
        ]:
            self.assertEqual(demo.replay(image, keys)["screen"].splitlines(), expected)

    def test_fusion(self):
        p = Program("""byte source[256]
byte dest[256]
proc main(a: byte,b: byte): byte
byte acc=0
for i=0 to 4
dest[i]=source[i]
acc+=source[i]
acc+=a*b
end
return acc
end""")
        for e in ENGINES:
            mem = p.memory((5, 7), {"source": bytes(range(10))})
            stats, ram = measure(p, e, mem)
            self.assertEqual(ram[p.result + 256], 185)
            self.assertEqual(ram[768:774], bytes([0, 1, 2, 3, 4, 0]))
            self.assertEqual(
                sum(stats[k] for k in ("dispatch", "fetch", "other")), stats["ticks"]
            )
            if e in ("stack-fused", "hybrid", "fused"):
                self.assertTrue(
                    {"mac", "copyat", "sumat", "up"} <= {r[2] for r in lower(p, e)[1]}
                )

    def test_widths(self):
        p = Program("""proc main(n: word): word
if n
return not n
end
return 0
end""")
        for n in (256, 0, 65535):
            _, ram = measure(p, "hybrid", p.memory((n,)))
            self.assertEqual(
                int.from_bytes(ram[256 + p.result : 258 + p.result], "little"),
                65535 - n if n else 0,
            )

    def test_array_bound(self):
        p = Program("byte data[5]\nproc main(n: byte): byte\nreturn data[n]\nend")
        with self.assertRaisesRegex(ValueError, "array bound"):
            measure(p, "hybrid", p.memory((5,)))
