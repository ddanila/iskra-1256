"""The compiler written in FAST, which runs on the simulated Iskra."""

import random
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tools.fast import selfhost
from tools.fast.projects import build
from tools.fast.runtime import execute, read

GCD = Path("examples/fast/self/gcd.fast").read_text()
START = "proc main(): byte\n"
COMPARE = {
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
    "<": lambda a, b: a < b,
    ">": lambda a, b: a > b,
    "<=": lambda a, b: a <= b,
    ">=": lambda a, b: a >= b,
}


def on_host(text):
    """The result of the same source with the Python compiler."""
    project = build(dict(entry="a.fast", files={"a.fast": text}, target="unharvard"))
    debug = project["debug"]
    ram = execute(
        project["bytes"],
        project["kind"],
        bytearray(4096),
        8192,
        debug["done"],
        boot=debug,
    )[1]
    return read(ram, debug["frames"]["main"]["result"])


class Endless(Exception):
    pass


class Program:
    """A random program, as text and as what it returns."""

    def __init__(self, seed):
        self.random = random.Random(seed)
        self.lines = [START.strip()]
        self.names = []
        self.visible = []
        self.counters = 0
        body = []
        for _ in range(self.random.randint(1, 5)):
            body.append(self.declare(1))
        body += self.block(1, self.random.randint(1, 9))
        value = self.operand()
        self.write(1, f"return {value}")
        self.write(0, "end")
        self.text = "\n".join(self.lines) + "\n"
        self.steps = 0
        values = {}
        found = self.run([*body, ("return", value)], values)
        self.result = found

    def write(self, depth, text):
        choose = self.random.random()
        if choose < 0.05:
            self.lines.append("")
        elif choose < 0.1:
            self.lines.append("  // while a = 5, № 1")
        spaces = " " * self.random.choice((0, 1, 4 * depth))
        self.lines.append(spaces + text + self.random.choice(("", "", " ", " // end")))

    def operand(self):
        if self.visible and self.random.random() < 0.65:
            return self.random.choice(self.visible)
        return self.random.choice((0, 1, 2, 5, 127, 128, 254, 255, self.byte()))

    def byte(self):
        return self.random.randrange(256)

    def declare(self, depth, value=None):
        name = self.random.choice(("a", "end_", "if1", "x", "by", "returns", "a_b"))
        name += str(len(self.names))
        value = self.operand() if value is None else value
        self.write(depth, f"byte {name} = {value}")
        self.names.append(name)
        self.visible.append(name)
        return "=", name, value

    def assign(self, depth, kept):
        names = [n for n in self.visible if n not in kept]
        if not names:
            return self.declare(depth) if len(self.names) < 15 else ("=", None, 0)
        name, op, value = (
            self.random.choice(names),
            self.random.choice(("", "+", "-")),
            self.operand(),
        )
        gap = self.random.choice(("", " "))
        self.write(depth, f"{name}{gap}{op}={gap}{value}")
        return op + "=", name, value

    def test(self):
        a, op, b = self.operand(), self.random.choice(list(COMPARE)), self.operand()
        gap = self.random.choice(("", " "))
        return f"{a}{gap}{op}{gap}{b}", (a, op, b)

    def block(self, depth, count, kept=()):
        body = []
        for _ in range(count):
            kind = self.random.random()
            if kind < 0.55 or depth > 5:
                body.append(self.assign(depth, kept))
            elif kind < 0.6:
                value = self.operand()
                self.write(depth, f"return {value}")
                body.append(("return", value))
            elif kind < 0.75 and len(self.names) < 15:
                counter = self.declare(depth, self.byte())
                name, step = counter[1], self.random.randint(1, 9)
                limit = min(255, counter[2] + step * self.random.randint(0, 5))
                self.write(depth, f"while {name} < {limit}")
                inner = self.block(depth + 1, self.random.randint(0, 4), (*kept, name))
                self.write(depth + 1, f"{name} += {step}")
                self.write(depth, "end")
                inner.append(("+=", name, step))
                body += [counter, ("while", (name, "<", limit), inner)]
            else:
                text, test = self.test()
                self.write(depth, "if " + text)
                yes = self.block(depth + 1, self.random.randint(0, 4), kept)
                no = []
                if self.random.random() < 0.5:
                    self.write(depth, "else")
                    no = self.block(depth + 1, self.random.randint(0, 4), kept)
                self.write(depth, "end")
                body.append(("if", test, yes, no))
        return body

    def run(self, body, values):
        def value(x):
            # A declaration that was skipped leaves the cell as it was.
            return x if isinstance(x, int) else values[x]

        def holds(test):
            return COMPARE[test[1]](value(test[0]), value(test[2]))

        for op, *rest in body:
            self.steps += 1
            if self.steps > 20000:
                raise Endless
            if op == "return":
                return value(rest[0])
            if op == "if":
                found = self.run(rest[1] if holds(rest[0]) else rest[2], values)
                if found is not None:
                    return found
            elif op == "while":
                while holds(rest[0]):
                    self.steps += 1
                    if self.steps > 20000:
                        raise Endless
                    found = self.run(rest[1], values)
                    if found is not None:
                        return found
            elif rest[0] is not None:
                old = 0 if op == "=" else value(rest[0])
                change = value(rest[1])
                values[rest[0]] = (old - change if op == "-=" else old + change) & 255
        return None


def programs(seeds):
    for seed in seeds:
        try:
            program = Program(seed)
            if len(selfhost.zones(program.text)) <= selfhost.LONGEST:
                yield seed, program
        except (Endless, KeyError):
            # It loops for ever or reads a variable that has no value.
            pass


class Compiler(unittest.TestCase):
    def test_gcd(self):
        made = selfhost.compile_and_run(GCD)
        self.assertEqual(made["result"], 17)
        self.assertEqual(on_host(GCD), 17)
        # Whatever RAM holds at power-on, the tape is the same.
        for seed in (0, 2, 3):
            self.assertEqual(
                selfhost.compile_and_run(GCD, seed, execute=False)["tape"], made["tape"]
            )

    def test_random_programs(self):
        def check(item):
            seed, program = item
            made = selfhost.compile_and_run(program.text, seed)
            self.assertEqual(made["result"], program.result, program.text)
            if seed % 4 == 0:
                self.assertEqual(on_host(program.text), program.result, program.text)

        with ThreadPoolExecutor(6) as pool:
            done = list(pool.map(check, programs(range(400))))
        self.assertGreater(len(done), 200)

    def test_circuit(self):
        first = selfhost.input_tape(GCD)
        self.assertIsNone(selfhost.replay(first, 200000))
        made = selfhost.compile_and_run(GCD)
        self.assertIsNone(selfhost.replay(made["tape"], 20000))

    def test_errors(self):
        """Wrong programs show the code and the line. The Python compiler refuses
        them too, unless it knows more of the language or has no such limit."""
        body = "byte a = 1\n{}\nreturn a\nend\n"
        block = "if a == 1\n"
        cases = [
            (
                START + body.format(text),
                code,
                3,
                text not in ("byte while = 2", "byte not = 2"),
            )
            for text, code in {
                "a = b": 7,
                "a = 256": 3,
                "a = 999": 3,
                "a = ": 1,
                "a == 1": 1,
                "a + = 1": 1,
                "a -=": 1,
                "a = 1 2": 1,
                "5 = a": 1,
                "b = a": 7,
                "byte a = 2": 12,
                "byte b -= 2": 1,
                "byte  b = 2": 1,
                "byte while = 2": 12,
                "byte not = 2": 12,
                "if a = 1": 1,
                "if a": 1,
                "if a ! 1": 1,
                "if a <> 1": 1,
                "if a < = 1": 1,
                "else": 5,
                "until a": 1,
            }.items()
        ]
        cases += [
            (START + body.format("a = a + 1"), 1, 3, False),
            (START + body.format("byte B = 1"), 1, 3, False),
            (START + body.format("\ta = 1"), 1, 3, False),
            ("byte a = 1\n", 1, 1, False),
            (START + "return 1 / 2\nend\n", 1, 2, False),
            ("\n", 1, 2, False),
            ("// x\n\nproc other(): byte\nreturn 1\nend\n", 1, 3, True),
            (START + "end\n", 6, 2, True),
            (START + "if 1 == 1\nreturn 1\nend\nend\n", 6, 5, True),
            (START + "while 1 == 1\nreturn 1\nend\nend\n", 6, 5, True),
            (START + "return 1\n", 5, 3, True),
            (START + "return 1\nend\nend\n", 1, 4, True),
            (START + "byte a = 1\n" + 17 * block, 8, 19, False),
            (START + "byte a = 1\n" + 65 * (block + "end\n"), 4, 131, False),
            (START + 140 * "\n" + "a = 1\n", 7, 142, True),
            (START + 1000 * "\n" + "a = 1\n", 7, 1002, True),
            (START + 3000 * "\n", 4, 0, False),
            (START + f"byte {'a' * 256} = 1\n", 12, 2, False),
        ]
        names = "".join(f"byte a{i} = {i}\n" for i in range(16))
        cases.append((START + names + "return a0\nend\n", 13, 17, False))
        for text, code, line, refused in cases:
            with self.subTest(text[:80]):
                with self.assertRaises(selfhost.Error) as found:
                    selfhost.compile_and_run(text, execute=False)
                self.assertEqual(
                    (found.exception.code, found.exception.line), (code, line)
                )
                if refused:
                    with self.assertRaises(ValueError):
                        on_host(text)

    def test_limits(self):
        """Fifteen variables, sixteen open blocks and a source that fills memory."""
        names = "".join(f"byte a{i} = {i}\n" for i in range(15))
        total = "".join(f"a0 += a{i}\n" for i in range(1, 15))
        deep = 16 * "if a1 == 1\n" + "a0 += 100\n" + 16 * "end\n"
        text = START + names + total + deep + "return a0\nend\n"
        text += "// " + "x" * (selfhost.LONGEST - len(text) - 4)
        self.assertEqual(len(selfhost.zones(text)), selfhost.LONGEST)
        self.assertEqual(selfhost.compile_and_run(text)["result"], sum(range(15)) + 100)
        with self.assertRaisesRegex(selfhost.Error, "4 0"):
            selfhost.compile_and_run(text + "x", execute=False)

    def test_tape_faults(self):
        def shown(tape):
            with tempfile.NamedTemporaryFile() as file:
                Path(file.name).write_bytes(tape)
                return selfhost.machine(f"insert={file.name}", "power=1", "run")[
                    0
                ].shown

        self.assertEqual(shown(selfhost.input_tape("\n")), "?1 2")
        # The source is missing, or the tape ends inside it.
        whole = selfhost.input_tape(START + 300 * "\n")
        compiler = len(whole) - 512
        self.assertEqual(shown(whole[:compiler]), "?16 0")
        self.assertEqual(shown(whole[:-256]), "?16 0")


if __name__ == "__main__":
    unittest.main()
