"""The compiler written in FAST, which runs on the simulated Iskra."""

import random
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from tools.fast import selfhost, trace
from tools.fast.cassette import programs as programs_on
from tools.fast.projects import build
from tools.fast.runtime import execute, read
from tools.fast.trace import models

GCD = Path("examples/fast/self/gcd.fast").read_text()
START = "proc main(): byte\n"
# The first segment fills an array, and the second one adds it up.
SEGMENTS = """byte n = 7
byte data[256]
proc count()
n += 1
end
segment
byte extra = 5
proc main()
for i = 0 to 9
data[i] = i + extra
end
count()
restart
end
segment
byte sum = 0
byte extra = 2
proc main(): byte
for i = 0 to 9
sum += data[i]
end
count()
return sum + n + extra
end
"""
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
    project = build(
        dict(entry="a.fast", files={"a.fast": text}, target="unharvard", kib=8)
    )
    last = [project, *project.get("segments", [])][-1]["debug"]
    ram = execute(
        project["bytes"],
        project["kind"],
        bytearray(8192),
        8192,
        last["done"],
        boot=project["debug"],
    )[1]
    return read(ram, last["frames"]["main"]["result"])


class Endless(Exception):
    pass


class Program:
    """A random program in FAST and the same one in Python, which tells its result.

    Everything lives in fixed cells on the Iskra, so the Python version keeps variables
    in one dictionary, V, and arrays in a list of pages, M. Some programs have segments,
    which share what stands before the first one.
    """

    WORDS = ("a", "end_", "if1", "x", "by", "returns", "a_b", "page2", "t")

    def __init__(self, seed):
        self.random = random.Random(seed)
        self.fast, self.python = [], []
        self.arrays, self.tables, self.consts = {}, {}, {}
        self.bytes, self.pages, self.procs = [], [], []
        self.scope, self.kept, self.names, self.loops = "", [], 0, []
        self.shared, self.fresh, self.last, self.starts = [], {}, True, []
        self.heading()
        self.procedures()
        if self.chance(0.3):
            for more in range(self.random.randint(0, 2), -1, -1):
                self.last = more == 0
                self.segment()
        else:
            self.main()
        self.text = "\n".join(self.fast) + "\n"

    def procedures(self):
        for _ in range(self.random.randint(0, 4)):
            self.procedure()

    def segment(self):
        """Another segment. It forgets the names of its own at the end."""
        names = self.arrays, self.tables, self.consts, self.bytes, self.pages
        names += self.procs, self.names, self.shared
        self.arrays, self.tables, self.consts = map(dict, names[:3])
        self.bytes, self.pages, self.procs = map(list, names[3:6])
        self.write(0, "segment", f"def start{len(self.starts)}():")
        self.fresh = {} if self.starts else self.fresh
        self.python.append("    pass")
        self.starts.append(f"start{len(self.starts)}")
        self.heading(1)
        # Tables stand in the text of the model, too.
        self.procedures()
        self.main()
        self.arrays, self.tables, self.consts, self.bytes, self.pages = names[:5]
        self.procs, self.names, self.shared = names[5:]

    def result(self):
        steps = 0

        def step():
            nonlocal steps
            steps += 1
            if steps > 3000:
                raise Endless

        def read(index, page):
            # The index comes first, and what it calls may turn the page.
            return space["M"][space["V"][page]][index]

        def store(index, page, new):
            space["M"][space["V"][page]][index] = new

        space = dict(V={}, M=[[0] * 256 for _ in range(32)], step=step)
        space.update(read=read, store=store)
        exec("\n".join(self.python), space)
        for start in self.starts[:-1]:
            space[start]()
            space[f"main_{start}"]()
        if self.starts:
            space[self.starts[-1]]()
        return space[f"main_{self.starts[-1] if self.starts else ''}"]()

    def chance(self, share):
        return self.random.random() < share

    def write(self, depth, fast, python=None):
        if self.chance(0.05):
            self.fast.append(self.random.choice(("", "  // while a = 5, № 1")))
        spaces = " " * self.random.choice((0, 1, 4 * depth))
        self.fast.append(spaces + fast + self.random.choice(("", "", " ", " // end")))
        if python:
            self.python.append("    " * depth + python)

    def name(self):
        self.names += 1
        return self.random.choice(self.WORDS) + str(self.names)

    def byte(self):
        return self.random.choice(
            (0, 1, 2, 5, 127, 128, 254, 255, self.random.randrange(256))
        )

    def heading(self, depth=0):
        """Global names. The model sets those of a segment in a function."""
        prefix = self.starts[-1] if self.starts else ""
        at = 16 * depth
        for size in self.random.sample((16, 100, 256, 512), self.random.randint(1, 4)):
            name = self.name()
            self.write(0, f"byte {name}[{size}]")
            self.arrays[name] = self.fresh[name] = at, size
            at += (size + 255) // 256
        for _ in range(self.random.randint(0, 2)):
            name, value = self.name(), self.byte()
            self.write(0, f"const {name} = {value}")
            self.consts[name] = value
        for _ in range(self.random.randint(0, 2)):
            name, text = self.name(), self.random.choice(("AB // 5", "?", "GO="))
            values = [self.byte() for _ in range(self.random.randint(16, 40))]
            row = ", ".join(map(str, values))
            self.write(0, f'table {name} = {row}, "{text}"')
            self.tables[name] = f"{prefix}{name}"
            values += text.encode()
            self.python.append(f"{'    ' * depth}global {prefix}{name}")
            self.python.append(f"{'    ' * depth}{prefix}{name} = {values}")
        for _ in range(self.random.randint(1, 4)):
            name, value = self.name(), self.byte()
            key = prefix + name
            self.write(0, f"byte {name} = {value}")
            self.python.append(f"{'    ' * depth}V['{key}'] = {value}")
            self.bytes.append((name, key))
        for _ in range(self.random.randint(0, 2)):
            name, (array, (at, _)) = self.name(), self.random.choice(self.whole())
            key = prefix + name
            self.write(0, f"page {name} = {array}")
            self.python.append(f"{'    ' * depth}V['{key}'] = {at}")
            self.pages.append((name, key))
        if not depth:
            self.shared_sum = self.bytes[0]
        self.shared = list(self.bytes)

    def whole(self):
        """The arrays that any index suits."""
        found = [x for x in self.arrays.items() if x[1][1] >= 256]
        if not found:
            name = self.name()
            self.write(0, f"byte {name}[256]")
            at = 24 if self.starts else 8
            self.arrays[name] = self.fresh[name] = at, 256
            found = [(name, (at, 256))]
        return found

    # Each of these returns the text in FAST and in Python.

    def simple(self):
        if self.bytes and self.chance(0.6):
            name, key = self.random.choice(self.bytes)
            return name, f"V['{key}']"
        if self.consts and self.chance(0.2):
            name = self.random.choice(list(self.consts))
            return name, str(self.consts[name])
        return (str(self.byte()),) * 2

    # Calls is the number of procedures that the text may call.

    def operand(self, depth, calls):
        kind = self.random.random() if depth < 3 else 0
        if kind < 0.45:
            return self.simple()
        if kind < 0.65:
            made = self.call([p for p in self.procs[:calls] if p[2]], calls, depth)
            if made:
                return made
        inside, python = self.value(depth + 1, calls)
        if kind < 0.7:
            return f"({inside})", python
        if kind < 0.75 and self.tables:
            name = self.random.choice(list(self.tables))
            low, python = self.masked(depth, calls)
            return f"{name}[{low}]", f"{self.tables[name]}[{python}]"
        if kind < 0.85 and self.pages:
            name, key = self.random.choice(self.pages)
            return f"{name}[{inside}]", f"read({python}, '{key}')"
        name = self.random.choice(list(self.arrays))
        at, size = self.arrays[name]
        if size < 256:
            inside, python = self.masked(depth, calls)
        return f"{name}[{inside}]", f"M[{at}][{python}]"

    def masked(self, depth, calls):
        fast, python = self.sum(depth + 1, calls)
        return f"{fast} and 15", f"({python} & 15)"

    def call(self, choice, calls, depth=0):
        if not choice:
            return None
        name, count, _, key = proc = self.random.choice(choice)
        # A later argument may only call what stands before the procedure.
        below = min(calls, self.procs.index(proc))
        given = [self.value(depth + 1, below if i else calls) for i in range(count)]
        gap = self.random.choice((", ", ","))
        fast, python = [[pair[i] for pair in given] for i in range(2)]
        return f"{name}({gap.join(fast)})", f"{key}({', '.join(python)})"

    def sum(self, depth=0, calls=99):
        fast, python = self.operand(depth, calls)
        while self.chance(0.3):
            sign = self.random.choice("+-")
            x, y = self.simple() if self.chance(0.6) else self.operand(depth + 1, calls)
            gap = self.random.choice(("", " "))
            fast += gap + sign + gap + x
            python = f"({python} {sign} {y} & 255)"
        return fast, python

    def value(self, depth=0, calls=99):
        fast, python = self.sum(depth, calls)
        for word, sign in ("and", "&"), ("xor", "^"), ("or", "|"):
            if self.chance(0.1):
                n = self.byte()
                fast, python = f"{fast} {word} {n}", f"({python} {sign} {n})"
        return fast, python

    def comparison(self, calls):
        (a, x), (b, y) = self.sum(0, calls), self.simple()
        if self.chance(0.3):
            b, y = self.sum(0, calls)
        sign, gap = self.random.choice(list(COMPARE)), self.random.choice(("", " "))
        return f"{a}{gap}{sign}{gap}{b}", f"{x} {sign} {y}"

    def test(self):
        if self.chance(0.15):
            return self.value()
        fast, python = self.comparison(99)
        while self.chance(0.3):
            word, (more, same) = self.random.choice(("and", "or")), self.comparison(0)
            fast, python = f"{fast} {word} {more}", f"{python} {word} {same}"
        return fast, python

    # Statements

    def declare(self, depth, given=None):
        # Another procedure may use the same name.
        self.names -= self.chance(0.1) and self.scope not in ("", "main")
        name = self.name()
        while (name, self.scope + name) in self.bytes or self.taken(name):
            name = self.name()
        fast, python = given or self.value()
        key = self.scope + name
        self.write(depth, f"byte {name} = {fast}", f"V['{key}'] = {python}")
        self.own.add(name)
        self.bytes.append((name, key))
        return name, key

    def taken(self, name):
        shared = [n for n, _ in self.shared + self.pages] + [p[0] for p in self.procs]
        return name in {*shared, *self.arrays, *self.tables, *self.consts, *self.own}

    def assign(self, depth):
        names = [x for x in self.bytes if x not in self.kept]
        kind = self.random.random()
        if kind < 0.25 or not names:
            name = self.random.choice(list(self.arrays))
            at, size = self.arrays[name]
            more = self.chance(0.3)
            calls = 0 if more else 99
            fast, python = self.simple()
            if size < 256:
                fast = python = str(self.random.randrange(16))
                if self.chance(0.3):
                    fast, python = self.masked(1, calls)
            elif self.chance(0.5):
                fast, python = self.value(1, calls)
            old, put = f"M[{at}][{python}]", f"M[{at}][{python}] = new"
            if size >= 256 and self.pages and self.chance(0.5):
                name, key = self.random.choice(self.pages)
                old = f"read({python}, '{key}')"
                put = f"store({python}, '{key}', new)"
            value, python = self.value()
            sign = self.random.choice("+-") if more else ""
            if more:
                python = f"{old} {sign} {python} & 255"
            self.write(depth, f"{name}[{fast}] {sign}= {value}", f"new = {python}")
            self.python.append("    " * depth + put)
        elif kind < 0.6:
            (name, key), (fast, python) = self.random.choice(names), self.value()
            self.write(depth, f"{name} = {fast}", f"V['{key}'] = {python}")
        else:
            (name, key), (fast, python) = self.random.choice(names), self.simple()
            if self.chance(0.3):
                fast, python = self.value()
            sign, gap = self.random.choice("+-"), self.random.choice(("", " "))
            self.write(
                depth,
                f"{name}{gap}{sign}={gap}{fast}",
                f"V['{key}'] = V['{key}'] {sign} {python} & 255",
            )

    def turn(self, depth):
        name, key = self.random.choice(self.pages)
        array, (at, size) = self.random.choice(self.whole())
        self.write(depth, f"{name} = {array}", f"V['{key}'] = {at}")
        if size > 256 and self.chance(0.7):
            self.write(depth, f"{name} += 1", f"V['{key}'] += 1")

    def count(self, depth):
        """A FOR loop, with a new counter or an old one."""
        names = [x for x in self.bytes if x not in self.kept + self.shared]
        if names and self.chance(0.4):
            name, key = self.random.choice(names)
        else:
            name = self.name()
            while self.taken(name) or (name, self.scope + name) in self.bytes:
                name = self.name()
            key = self.scope + name
            self.own.add(name)
        (a, x), (b, y) = self.simple(), self.value()
        if self.chance(0.7):
            n = self.random.choice((0, 3, 128, 250))
            (a, x), (b, y) = ((str(n + self.random.randrange(6)),) * 2 for _ in "ab")
        word, end, step = self.random.choice(
            (("to", "1", ""), ("downto", "-1", ", -1"))
        )
        self.write(depth, f"for {name} = {a} {word} {b}", f"V['{key}'] = {x}")
        self.python.append(
            "    " * depth
            + f"for V['{key}'] in range(V['{key}'], ({y}) + {end}{step}):"
        )
        self.python.append("    " * (depth + 1) + "step()")
        if (name, key) not in self.bytes:
            self.bytes.append((name, key))
        self.kept.append((name, key))
        self.loops.append("for")
        self.block(depth + 1, self.random.randint(0, 3))
        self.loops.pop()
        self.kept.remove((name, key))
        self.write(depth, "end")

    def loop(self, depth):
        if self.chance(0.4):
            return self.count(depth)
        counter = self.declare(depth, (str(self.byte()),) * 2)
        name, key = counter
        self.kept.append(counter)
        step = self.random.randint(1, 60)
        endless = self.chance(0.6)
        repeat = endless and self.chance(0.5)
        self.loops.append("repeat" if repeat else "while")
        if endless:
            self.write(depth, "repeat" if repeat else "while true", "while True:")
        else:
            limit = self.byte()
            self.write(depth, f"while {name} < {limit}", f"while V['{key}'] < {limit}:")
        self.python.append("    " * (depth + 1) + "step()")
        self.block(depth + 1, self.random.randint(0, 3))
        self.write(depth + 1, f"{name} += {step}", f"V['{key}'] += {step}")
        # It wraps round to small numbers at the end.
        self.python.append("    " * (depth + 1) + f"V['{key}'] &= 255")
        if repeat:
            fast, python = f"{name} < {step}", f"V['{key}'] < {step}"
            if self.chance(0.4):
                more, same = self.comparison(0)
                fast, python = f"{fast} or {more}", f"{python} or {same}"
            self.write(depth, f"until {fast}")
            self.python.append("    " * (depth + 1) + f"if {python}: break")
        elif endless or step > 1:
            limit = step if endless else 255 - step
            sign = "<" if endless else ">"
            self.write(depth + 1, f"if {name} {sign} {limit}")
            self.python.append("    " * (depth + 1) + f"if V['{key}'] {sign} {limit}:")
            self.write(depth + 2, "break", "break")
            self.write(depth + 1, "end")
        if not repeat:
            self.write(depth, "end")
        self.loops.pop()
        self.kept.remove(counter)

    def choice(self, depth):
        (fast, python), more = self.test(), True
        self.write(depth, f"if {fast}", f"if {python}:")
        self.block(depth + 1, self.random.randint(0, 3))
        while more and self.chance(0.4):
            if self.chance(0.4):
                fast, python = self.test()
                self.write(depth, f"else if {fast}", f"elif {python}:")
            else:
                self.write(depth, "else", "else:")
                more = False
            self.block(depth + 1, self.random.randint(0, 3))
        self.write(depth, "end")

    def leave(self, depth):
        if self.gives:
            fast, python = self.value()
            self.write(depth, f"return {fast}", f"return {python}")
        elif self.scope == "main":
            self.write(depth, "restart", "return")
        else:
            self.write(depth, "return", "return")

    def block(self, depth, count):
        visible = len(self.bytes)
        self.python.append("    " * depth + "pass")
        for _ in range(count):
            kind = self.random.random()
            if kind < 0.15 and self.names < 60:
                self.declare(depth)
            elif kind < 0.5 or depth > 4:
                self.assign(depth)
            elif kind < 0.6 and self.pages:
                self.turn(depth)
            elif kind < 0.7 and self.procs:
                self.write(depth, *self.call(self.procs, 99))
            elif kind < 0.8 and self.names < 60:
                self.loop(depth)
            elif kind < 0.84 and depth > 1:
                self.leave(depth)
                break
            elif kind < 0.87 and depth > 1 and self.loops:
                word = "break" if self.loops[-1] != "for" else "continue"
                word = self.random.choice(("break", word))
                self.write(depth, word, word)
                break
            else:
                self.choice(depth)
        if depth > 1:
            # What a block declares may never get a value.
            del self.bytes[visible:]

    def procedure(self):
        name, self.gives, self.own = f"{self.name()}_", self.chance(0.6), set()
        key = (self.starts[-1] if self.starts else "") + name
        self.scope = key
        parameters = [self.name() for _ in range(self.random.randint(0, 3))]
        self.own.update(parameters)
        result = ": byte" if self.gives else ""
        self.write(
            0,
            f"proc {name}({', '.join(p + ': byte' for p in parameters)}){result}",
            f"def {key}({', '.join(parameters)}):",
        )
        self.python.append("    step()")
        for p in parameters:
            self.python.append(f"    V['{key + p}'] = {p}")
        self.bytes += [(p, key + p) for p in parameters]
        self.block(1, self.random.randint(1, 4))
        if self.gives:
            self.leave(1)
        self.write(0, "end")
        self.bytes = list(self.shared)
        self.procs.append((name, len(parameters), self.gives, key))

    def main(self):
        self.gives, self.own, self.scope = self.last, set(), "main"
        result = ": byte" if self.last else ""
        start = self.starts[-1] if self.starts else ""
        self.write(0, f"proc main(){result}", f"def main_{start}():")
        # RAM holds anything at first.
        name, key = self.declare(1, ("0", "0"))
        self.write(1, "while true", "for i in range(256):")
        for array, (at, size) in self.fresh.items():
            for page in range((size + 255) // 256):
                if page:
                    spare = f"p{self.names}_"
                    self.fast += [f"page {spare} = {array}", f"{spare} += 1"]
                    self.names += 1
                    self.fast.append(f"{spare}[{name}] = {name}")
                elif size < 256:
                    self.fast += [f"if {name} < {size}", f"{array}[{name}] = {name}"]
                    self.fast.append("end")
                else:
                    self.fast.append(f"{array}[{name}] = {name}")
                self.python.append(f"        M[{at + page}][i] = i")
        self.fast += [f"{name} += 1", f"if {name} == 0", "break", "end", "end"]
        self.block(1, self.random.randint(2, 8))
        total, key = self.declare(1)
        for name, other in self.bytes:
            self.write(1, f"{total} += {name}", f"V['{key}'] += V['{other}']")
        if self.last:
            self.write(1, f"return {total}", f"return V['{key}'] & 255")
        else:
            # The next segment finds the sum in a variable that it knows.
            name, other = self.shared_sum
            self.write(1, f"{name} = {total}", f"V['{other}'] = V['{key}'] & 255")
            self.write(1, "restart")
        self.write(0, "end")


def programs(seeds):
    for seed in seeds:
        program = Program(seed)
        try:
            yield seed, program, program.result()
        except Endless:
            pass


HEAD = """byte arr[16]
byte g = 1
page p = arr
table tab = 1, 2
proc f(n: byte): byte
return n
end
proc q()
end
"""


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
        # The program itself needs only the smallest machine.
        with tempfile.TemporaryDirectory() as folder:
            tape, ram = Path(folder, "tape"), Path(folder, "ram")
            tape.write_bytes(made["tape"])
            selfhost.machine("kib=4", f"insert={tape}", "power=1", "run", f"ram={ram}")
            self.assertEqual(len(ram.read_bytes()), 4096)
            self.assertEqual(ram.read_bytes()[selfhost.RESULT], 17)

    def test_generations(self):
        """The compiler compiles itself, and the result makes the same bytes again."""
        self.assertNotEqual(selfhost.generation(1), selfhost.generation(2))
        self.assertEqual(selfhost.generation(2), selfhost.generation(3))

    def test_random_programs(self):
        """The model, two generations and the Python compiler agree."""

        def check(item):
            seed, program, result = item
            for by in (1, 2):
                made = selfhost.compile_and_run(program.text, seed, by=by)
                self.assertEqual(made["result"], result, program.text)
            if seed % 4 == 1:
                go = selfhost.compile_and_go(program.text, seed)[0]
                self.assertEqual(go, result, program.text)
            if seed % 4 == 0:
                self.assertEqual(on_host(program.text), result, program.text)

        selfhost.generation(2)
        with ThreadPoolExecutor(6) as pool:
            done = list(pool.map(check, programs(range(300))))
        self.assertGreater(len(done), 200)

    def test_circuit(self):
        """From power-on to the result with one cassette, and a recording from Reset."""
        for by in (1, 2):
            tape = selfhost.input_tape(GCD, by)
            self.assertIsNone(selfhost.replay(tape, 2_000_000, [selfhost.NO]))
        tape = selfhost.input_tape(SEGMENTS, 2)
        self.assertIsNone(selfhost.replay(tape, 3_000_000, [selfhost.NO]))
        made = selfhost.compile_and_run(GCD, by=2, kib=selfhost.LEAST)
        steps = made["stops"][2].instructions + 8
        self.assertIsNone(selfhost.replay(made["tape"], steps))

    def test_circuit_difference(self):
        """A machine with more RAM is found out."""

        def changed(*arguments):
            calls, data, env = models(*arguments)
            calls[1][4] = "12"
            return calls, data, env

        with patch.object(trace, "models", changed):
            found = selfhost.replay(selfhost.input_tape(GCD), 300_000)
        self.assertNotEqual(found["reference"], found["edge"])

    def test_one_cassette(self):
        """The program lands behind its source, and starts without another cassette."""
        result, tape = selfhost.compile_and_go(GCD, kib=selfhost.LEAST)
        self.assertEqual(result, 17)
        before = selfhost.input_tape(GCD)
        self.assertEqual(tape[: len(before)], before)
        self.assertEqual(
            tape[len(before) :], selfhost.compile_and_run(GCD, execute=False)["tape"]
        )

    def test_segments(self):
        """They share variables, and the last one ends the program."""
        for by in (1, 2):
            made = selfhost.compile_and_run(SEGMENTS, by=by, kib=selfhost.LEAST)
            self.assertEqual(made["result"], 95 + 9 + 2)
            self.assertEqual(len(programs_on(made["tape"])), 2)
        self.assertEqual(on_host(SEGMENTS), 95 + 9 + 2)

    def test_errors(self):
        """Wrong programs show the code and the line. The Python compiler refuses
        them too, unless it knows more of the language or has no such limit."""
        body = HEAD + START + "byte a = 1\n{}\nreturn a\nend\n"
        two = HEAD + "proc two(x: byte, y: byte): byte\nreturn x\nend\n" + START
        whole = START + "return 1\nend\n"
        refused = {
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
            "byte g = 2": 12,
            "byte b -= 2": 1,
            "if a = 1": 1,
            "if a ! 1": 1,
            "if a <> 1": 1,
            "if a < = 1": 1,
            "else": 5,
            "until a": 5,
            "a = arr[1": 1,
            "a = q()": 7,
            "q(1)": 6,
            "f()": 6,
            "f(1, 2)": 6,
            "a = f(a": 1,
            "a = f(1) f(2)": 1,
            "tab[1] = 2": 7,
            "g = tab": 7,
            "a = g[1]": 1,
            "f = 1": 1,
            "a = h(1)": 7,
            "io(1, 2)": 6,
            "break": 6,
            "return": 6,
            "proc z()": 6,
            "restart 1": 1,
            "continue": 6,
            "until a == 1": 5,
            "for a = 1": 1,
            "for a = 1 to": 1,
            "for a = 1 to 256": 3,
            "a = (1 + 2": 1,
            "a = 1 + (2, 3)": 1,
            "a = 1 + q()": 7,
            "a = 1 + arr[2": 1,
            "a = poll(1)": 6,
            "arr[1 = 2": 1,
            "a xor= 1": 1,
        }
        larger = {
            "byte while = 2": 12,
            "byte not = 2": 12,
            "byte B = 1": 1,
            "word w = 1": 7,
            "\ta = 1": 1,
            "a = a * 2": 1,
            "a = not a": 1,
            "if (a == 1) or a == 2": 1,
            "if a == 1 or f(a) == 1": 6,
            "if a or a == 1": 6,
            "arr[f(a)] += 1": 6,
            "for g = 1 to 2": 12,
            "a = a and g": 6,
            "a = a and 1 + 2": 6,
            "a = a or 1 xor 2": 6,
            "const k = 1": 6,
            "byte big[16]": 6,
        }
        cases = [(body.format(x), n, 12, True) for x, n in refused.items()]
        cases += [(body.format(x), n, 12, False) for x, n in larger.items()]
        cases += [
            (two + "return two(1, two(2, 3))\nend\n", 6, 14, False),
            (START + "byte a = 1\nif a == 1\nuntil a == 1\n", 5, 4, True),
            (START + "repeat\nend\nreturn 1\nend\n", 5, 3, True),
            (START + "end\n", 6, 2, True),
            (START + "if 1 == 1\nreturn 1\nend\nend\n", 6, 5, True),
            (START + "return 1\n", 5, 3, True),
            (whole + "end\n", 6, 4, True),
            (whole + whole, 6, 4, True),
            ("proc f()\nreturn 1\nend\n" + whole, 6, 2, True),
            ("proc f()\nf()\nend\n" + whole, 10, 2, True),
            ("proc f(a: byte,)\nend\n" + whole, 1, 1, True),
            ("byte a[0]\n" + whole, 3, 1, True),
            ("byte a[7937]\n" + whole, 3, 1, True),
            ('table a = "$"\n' + whole, 1, 1, True),
            ('table a = "AB\n' + whole, 1, 1, True),
            ("\n", 6, 2, False),
            (START + 1000 * "\n" + "a = 1\n", 7, 1002, True),
            (START + f"byte {'a' * 16} = 1\nreturn 1\nend\n", 12, 2, False),
            (START + "byte a = 1\n" + 17 * "if a == 1\n", 8, 19, False),
            (START + "byte a = 1\n" + 256 * "if a == 1\nend\n", 4, 513, False),
            (START + f"return 1{127 * ' + 7'}\nend\n", 2, 2, False),
            (SEGMENTS.replace("+ extra\nend\n", "+ sum\nend\n", 1), 7, 10, True),
            (SEGMENTS.replace("n += 1\n", "n += extra\n"), 7, 4, True),
            (SEGMENTS.replace("byte sum", "byte n"), 12, 16, True),
            (SEGMENTS + "segment\n", 6, 26, True),
            (SEGMENTS + "segment\nsegment\n", 6, 26, True),
            (SEGMENTS + "segment 2\n", 1, 25, True),
            (whole + "segment\n" + whole, 6, 4, True),
            (SEGMENTS.replace("n += 1\nend\n", "n += 1\n"), 5, 5, True),
            (SEGMENTS.replace("restart\nend\n", "restart\n"), 5, 14, True),
            ("table a = 1" + 224 * ", 1" + "\n" + whole, 4, 1, False),
        ]
        names = "".join(f"byte a{i} = {i}\n" for i in range(84))
        cases.append((names + whole, 13, 84, False))
        for text, code, line, both in cases:
            with self.subTest(text[-60:]):
                with self.assertRaises(selfhost.Error) as found:
                    selfhost.compile_and_run(text, execute=False)
                self.assertEqual(
                    (found.exception.code, found.exception.line), (code, line)
                )
                if both:
                    with self.assertRaises(ValueError):
                        on_host(text)

    def test_limits(self):
        """As many variables and open blocks as there may be, and much code."""
        names = "".join(f"byte a{i} = {i}\n" for i in range(83))
        total = "".join(f"a0 += a{i}\n" for i in range(1, 83))
        deep = 16 * "if a1 == 1\n" + "a0 += 100\n" + 16 * "end\n"
        text = names + START + total + deep + "return a0\nend\n"
        made = selfhost.compile_and_run(text)
        self.assertEqual(made["result"], sum(range(83)) + 100 & 255)
        # The program reaches the upper half of the card, but no further.
        text = names + START + "{}return a80\nend\n"
        made = selfhost.compile_and_run(text.format(500 * "a80 -= a81\n"))
        self.assertGreater(len(made["tape"]), 4096 + 256)
        self.assertEqual(made["result"], (80 - 500 * 81) & 255)
        with self.assertRaisesRegex(selfhost.Error, "4 "):
            selfhost.compile_and_run(text.format(1000 * "a80 -= a81\n"), execute=False)
        with self.assertRaisesRegex(selfhost.Error, "4 "):
            selfhost.compile_and_run(
                START + "byte a = 1\n" + 2300 * "a = 1\n", execute=False, kib=16
            )

    def test_memory(self):
        """A source that is too long for 8 KiB of data RAM compiles with 16 KiB."""
        text = START + "byte a = 1\n" + 700 * "a += 1\n" + "return a\nend\n"
        with self.assertRaisesRegex(selfhost.Error, "4 "):
            selfhost.compile_and_run(text, execute=False, kib=selfhost.LEAST)
        self.assertEqual(selfhost.compile_and_run(text)["result"], 701 & 255)

    def test_tape_faults(self):
        def shown(tape):
            with tempfile.NamedTemporaryFile() as file:
                Path(file.name).write_bytes(tape)
                actions = f"kib={selfhost.LEAST}", f"insert={file.name}", "power=1"
                return selfhost.machine(*actions, "run")[0].shown

        compiler = len(selfhost.generation(1))
        whole = selfhost.input_tape(START + 300 * "\n")
        # The source is missing, or the tape ends inside it.
        self.assertEqual(shown(whole[:compiler]), "?16 1")
        self.assertEqual(shown(whole[: compiler + 256]), "?16 239")


if __name__ == "__main__":
    unittest.main()
