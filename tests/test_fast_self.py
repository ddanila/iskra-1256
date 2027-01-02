"""The compiler written in FAST, which runs on the simulated Iskra."""

import random
import re
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from math import isqrt
from pathlib import Path
from unittest.mock import patch

from tools.fast import selfhost, trace
from tools.fast.cassette import programs as programs_on
from tools.fast.export import lessons
from tools.fast.modules import in_order
from tools.fast.projects import build
from tools.fast.runtime import execute, read
from tools.fast.trace import models
from tools.interactive.machines import built_on_iskra, listed, screen, typed
from tools.interactive.observer import run as launch
from tests.test_fractions import Formulas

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
OPERATORS = {
    "*": lambda a, b: a * b,
    "/": lambda a, b: a // b,
    "mod": lambda a, b: a % b,
    "shl": lambda a, b: a << b if b < 16 else 0,
    "shr": lambda a, b: a >> b if b < 16 else 0,
    "and": lambda a, b: a & b,
    "or": lambda a, b: a | b,
    "xor": lambda a, b: a ^ b,
}


def on_host(text, files=()):
    """The result of the same source with the Python compiler."""
    files = {**dict(files), "a.fast": text}
    project = build(dict(entry="a.fast", files=files, target="unharvard", kib=8))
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
    in one dictionary, V, and arrays in a list of pages, M. Arrays of words are in W and
    strings in S. Some programs have segments, which share what stands before the first
    one.

    An expression is a tree first. Its nodes are ("number", n) with its text behind it if
    that is not n, ("variable", name, key, kind), ("text", FAST, Python, kind) for what is
    ready, ("cast", kind, x), ("not", x), ("-", x), ("isqrt", x) and (operator, x, y), where
    MIN and MAX count as operators. ("alone", x) is the value behind += and the like, which
    gets no sign from the left side. A kind is the place of the type in TYPES. A comparison
    is a BOOL, and the last two have a sign.
    Types mix freely, since every operation has 16 bits.
    """

    TYPES = "bool", "byte", "word", "sbyte", "integer"

    WORDS = ("a", "end_", "if1", "x", "by", "returns", "a_b", "page2", "t")

    def __init__(self, seed):
        self.random = random.Random(seed)
        self.assembler = random.Random(-seed)
        self.fast, self.python = [], []
        self.arrays, self.tables, self.consts = {}, {}, {}
        # What the pages of all segments may show
        self.lasting = {}
        self.variables = [[] for _ in self.TYPES]
        self.pages, self.procs, self.lists, self.strings = [], [], {}, {}
        self.scope, self.kept, self.names, self.loops = "", [], 0, []
        self.shared, self.fresh, self.last, self.starts = self.variables, {}, True, []
        self.fresh_lists, self.rows = {}, 0
        self.records, self.fields = set(), []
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
        names = self.arrays, self.tables, self.consts, self.lists, self.strings
        others = self.variables, self.shared, self.pages, self.procs, self.names
        self.arrays, self.tables, self.consts, self.lists, self.strings = map(
            dict, names
        )
        self.variables = list(map(list, self.variables))
        self.pages, self.procs = list(self.pages), list(self.procs)
        self.write(0, "segment", f"def start{len(self.starts)}():")
        if self.starts:
            self.fresh, self.fresh_lists, self.fields = {}, {}, []
        self.python.append("    pass")
        self.starts.append(f"start{len(self.starts)}")
        self.rows = 0
        self.lasting = {key: dict(self.arrays) for _, key in self.pages}
        self.heading(1)
        # Tables stand in the text of the model, too.
        self.procedures()
        self.main()
        self.arrays, self.tables, self.consts, self.lists, self.strings = names
        self.variables, self.shared, self.pages, self.procs, self.names = others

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

        def at(pages, page, index):
            return pages[page + index // 256][index % 256]

        def put(pages, page, index, new):
            pages[page + index // 256][index % 256] = new

        def wrap(n, bits):
            half = 1 << bits - 1
            return (n + half) % (2 * half) - half

        def div(a, b):
            return abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)

        def rem(a, b):
            return a - div(a, b) * b

        space = dict(V={}, M=[[0] * 256 for _ in range(32)], step=step)
        space.update(W={}, S={}, at=at, put=put, wrap=wrap, div=div, rem=rem)
        space.update(read=read, isqrt=isqrt)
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

    def literal(self, n):
        """A number in one of its notations"""
        if n < 0 or self.chance(0.8):
            return str(n)
        text = self.random.choice((f"0x{n:x}", f"0X{n:04X}", f"0b{n:b}", f"0b{n:_b}"))
        return self.random.choice((text, f"{n:_}"))

    def comma(self):
        """A line may end behind it."""
        return self.random.choice((", ", ",")) + (self.chance(0.08) and "\n  " or "")

    def heading(self, depth=0):
        """Global names. The model sets those of a segment in a function."""
        prefix = self.starts[-1] if self.starts else ""
        at = 16 * depth
        for size in self.random.sample((16, 100, 256, 512), self.random.randint(1, 4)):
            name = self.name()
            self.write(0, f"byte {name}[{size}]")
            self.arrays[name] = self.fresh[name] = at, size
            at += (size + 255) // 256
        for _ in range(self.random.randint(0, 3)):
            tree = self.number(self.random.randint(1, 4))
            name = self.name()
            self.write(0, f"const {name} = {tree[1]}")
            self.consts[name] = tree[1]
        for _ in range(self.random.randint(0, 2)):
            name, text = self.name(), self.random.choice(("AB // 5", "?", "GO="))
            values = [self.byte() for _ in range(self.random.randint(16, 40))]
            kind = self.random.choice((1, 1, 3))
            if kind == 3:
                values = [(n + 128) % 256 - 128 for n in values]
            row = "".join(self.literal(n) + self.comma() for n in values)
            of = ": sbyte" if kind == 3 else self.random.choice(("", ": byte"))
            self.write(0, f'table {name}{of} = {row}"{text}"')
            self.tables[name] = f"{prefix}{name}", kind
            values += text.encode()
            self.python.append(f"{'    ' * depth}global {prefix}{name}")
            self.python.append(f"{'    ' * depth}{prefix}{name} = {values}")
        for _ in range(self.random.randint(1, 4)):
            name, value = self.name(), self.byte()
            key = prefix + name
            self.write(0, f"byte {name} = {value}")
            self.python.append(f"{'    ' * depth}V['{key}'] = {value}")
            self.variables[1].append((name, key))
        for _ in range(self.random.randint(0, 5)):
            name, kind = self.name(), self.random.choice((0, 2, 2, 3, 4))
            tree = self.number(kind)
            key = prefix + name
            self.write(0, f"{self.TYPES[kind]} {name} = {self.show(tree)}")
            self.python.append(f"{'    ' * depth}V['{key}'] = {tree[1]}")
            self.variables[kind].append((name, key))
        if self.chance(0.4):
            self.record(prefix)
        for kind in (2, 4):
            if self.chance(0.3):
                name, size = self.name(), self.random.choice((32, 100, 128))
                self.write(0, f"{self.TYPES[kind]} {name}[{size}]")
                self.lists[name] = self.fresh_lists[name] = prefix + name, size, kind
        # A program has 12 arrays at most.
        names = {name.split("#")[0] for name in [*self.lists, *self.strings]}
        if self.chance(0.4) and len(self.arrays) + len(names) < 9:
            self.record_array(prefix)
        if self.chance(0.3):
            name, size = self.name(), self.random.randint(1, 9)
            self.write(0, f"string {name}[{size}]")
            self.python.append(f"{'    ' * depth}S['{prefix + name}'] = []")
            self.strings[name] = prefix + name, size
        for _ in range(self.random.randint(0, 2)):
            name, (array, (at, _)) = self.name(), self.random.choice(self.whole())
            key = prefix + name
            self.write(0, f"page {name} = {array}")
            self.python.append(f"{'    ' * depth}V['{key}'] = {at}")
            self.pages.append((name, key))
        if not depth:
            self.shared_sum = self.variables[1][0]
        self.shared = list(map(list, self.variables))

    def record(self, prefix):
        """A record, whose fields are variables like others"""
        name, count = self.name(), self.random.randint(1, 4)
        kinds = [self.random.randrange(5) for _ in range(count)]
        fields = [f"{self.random.choice(self.WORDS)}{i}" for i in range(count)]
        rows = (f"{x}: {self.TYPES[k]}" for x, k in zip(fields, kinds))
        self.write(0, f"record {name}({self.comma().join(rows)})")
        self.records.add(name)
        for field, kind in zip(fields, kinds):
            whole = f"{name}.{field}", f"{prefix}{name}.{field}"
            self.variables[kind].append(whole)
            self.fields.append((*whole, kind))

    def record_array(self, prefix):
        """An array of records. Each field is like an array of its own."""
        name, size = self.name(), self.random.choice((32, 33, 51, 64))
        kinds, fields = [self.random.randrange(5) for _ in range(5)], []
        while sum(1 + (kind in (2, 4)) for kind in kinds) * size > 256:
            kinds.pop()
        for i, kind in enumerate(kinds):
            fields.append(f"{self.random.choice(self.WORDS)}{i}: {self.TYPES[kind]}")
            field = f"{name}#{fields[-1].split(':')[0]}"
            self.lists[field] = self.fresh_lists[field] = prefix + field, size, kind
        self.write(0, f"record {name}[{size}]({self.comma().join(fields)})")
        self.records.add(name)

    @staticmethod
    def part(name, index):
        """An element of an array, or one of its fields"""
        array, _, field = name.partition("#")
        return f"{array}[{index}]" + (field and f".{field}")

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

    # Trees

    def number(self, kind):
        """A number that something of this kind can hold"""
        if kind == 0:
            value = self.random.randrange(2)
            return "number", value, ("false", "true")[value]
        if kind == 1:
            return "number", self.byte()
        if kind == 2:
            big = 256, 1000, 32767, 32768, 65535, self.random.randrange(65536)
            return "number", self.random.choice(big)
        half = 128 if kind == 3 else 32768
        edges = 0, 1, 2, 7, 100, half - 1, self.random.randrange(half)
        tree = "number", self.random.choice(edges)
        return self.minus(tree) if self.chance(0.4) else tree

    def minus(self, tree):
        """A number with another sign is still a number."""
        if tree[0] != "number":
            return "-", tree
        text = self.show(tree)
        return "number", -tree[1], f"-({text})" if text[0] == "-" else f"-{text}"

    def leaf(self, kind=1):
        """A number or a variable. The kind only says what is likely, unless it is 0."""
        if kind and self.chance(0.4):
            kind = self.random.randrange(5)
        if kind == 0:
            if self.variables[0] and self.chance(0.7):
                return "variable", *self.random.choice(self.variables[0]), 0
            return "cast", 0, self.number(0)
        if self.variables[kind] and self.chance(0.6):
            return "variable", *self.random.choice(self.variables[kind]), kind
        if self.consts and self.chance(0.2):
            name = self.random.choice(list(self.consts))
            return "number", self.consts[name], name
        tree = self.number(kind)
        return self.minus(tree) if kind == 1 and self.chance(0.15) else tree

    # Calls is the number of procedures that a tree may call. Without them it has no MIN,
    # MAX and ISQRT and does not divide by a variable, and it reads no string.

    def tree(self, kind, depth=0, calls=99):
        """A whole number of any type, or for kind 0 only something true or false"""
        if kind == 0:
            return self.truth(calls, depth)
        if depth > 2 or self.chance(0.3):
            return self.leaf(kind)
        share, again = self.random.random(), depth + 1
        if share < 0.12:
            return self.call(self.random.randrange(5), depth, calls) or self.leaf(kind)
        if share < 0.3:
            return self.element(self.random.randrange(1, 5), again, calls)
        if share < 0.38:
            other = self.random.randrange(1, 5)
            return "cast", other, self.tree(self.random.randrange(5), again, calls)
        if share < 0.42:
            return self.minus(self.tree(kind, again, calls))
        if share < 0.49:
            return self.truth(calls, again)
        if share < 0.51 and calls:
            # It never ends for a number below 0.
            return "isqrt", ("cast", 2, self.tree(kind, again, calls))
        left, right = (self.tree(kind, again, calls) for _ in "ab")
        if share < 0.55 and calls:
            return self.random.choice(("min", "max")), left, right
        if share < 0.62:
            if self.chance(0.6):
                right = self.number(self.random.randrange(1, 5))
            return self.random.choice(("and", "or", "xor")), left, right
        if share < 0.68:
            if self.chance(0.7):
                right = "number", self.random.randrange(18)
            return self.random.choice(("shl", "shr")), left, right
        if share < 0.76:
            sign, right = self.random.choice(("/", "mod")), self.number(kind)
            if calls and self.chance(0.6):
                # Never 0
                right = "or", self.tree(1, again, calls), ("number", 1)
            elif not right[1]:
                right = "number", 7
            return sign, left, right
        return self.random.choice("++++--*"), left, right

    def truth(self, calls, depth=0):
        """A tree that is true or false"""
        if depth > 2 or self.chance(0.3):
            return self.leaf(0)
        share, again = self.random.random(), depth + 1
        if share < 0.1:
            return self.call(0, depth, calls) or self.leaf(0)
        if share < 0.25 and any(own == 0 for _, _, own in self.lists.values()):
            return self.element(0, again, calls)
        if share < 0.8:
            return self.comparison(calls, again)
        left, right = (self.truth(calls, again) for _ in "ab")
        return self.random.choice(("and", "or", "xor", "==")), left, right

    def signed(self, tree):
        """One operand with a sign gives it to the whole expression."""
        name = tree[0]
        if name == "number":
            return str(tree[-1])[0] == "-" or tree[1] < 0
        if name in ("variable", "text"):
            return tree[3] > 2
        if name == "cast" and tree[1]:
            return tree[1] > 2
        if name == "isqrt":
            return False
        parts = tree[2:] if name == "cast" else tree[1:]
        return name == "-" and len(tree) == 2 or any(map(self.signed, parts))

    RANKS = {
        x: i
        for i, row in enumerate(
            (
                ("or",),
                ("xor",),
                ("and",),
                COMPARE,
                ("shl", "shr"),
                "+-",
                ("*", "/", "mod"),
            )
        )
        for x in row
    }

    def show(self, tree, rank=0):
        """The tree in FAST, with the brackets that it needs and sometimes more."""
        name = tree[0]
        if name == "number":
            text = tree[2] if len(tree) > 2 else self.literal(tree[1])
            own = 8 if text[0] == "-" else 9
        elif name in ("variable", "text"):
            text, own = tree[1], 9
        elif name == "cast":
            text, own = self.show(tree[2]), 9
            if tree[1]:
                text = f"{self.TYPES[tree[1]]}({text})"
        elif name in ("min", "max", "isqrt"):
            text, own = self.comma().join(map(self.show, tree[1:])), 9
            text = f"{name}({text})"
        elif len(tree) == 2:
            text, own = f"{name} {self.show(tree[1], 8)}", 8
        else:
            own = self.RANKS[name]
            gap = " " if name[0].isalpha() or self.chance(0.7) else ""
            text = f"{self.show(tree[1], own)}{gap}{name}{gap}"
            text += self.show(tree[2], own + 1)
        return f"({text})" if own < rank or self.chance(0.05) else text

    def model(self, tree, sign=None):
        """The tree in Python. Every step has 16 bits."""
        sign = self.signed(tree) if sign is None else sign
        name, whole = tree[0], 4 if sign else 2
        if name == "number":
            return self.fit(str(tree[1]), whole)
        if name in ("variable", "text"):
            text = f"V['{tree[2]}']" if name == "variable" else tree[2]
            return self.fit(text, 4) if sign and tree[3] == 2 else text
        if name == "cast":
            if not tree[1]:
                return self.model(tree[2])
            return self.fit(self.fit(self.model(tree[2]), tree[1]), whole)
        if name == "isqrt":
            return f"isqrt({self.model(tree[1])})"
        if name == "alone":
            return self.fit(self.model(tree[1]), whole)
        if name in ("min", "max"):
            # Each operand settles its own sign. If one has it, both are compared with it.
            own = 4 if self.signed(tree) else 2
            parts = ", ".join(self.fit(self.model(x), own) for x in tree[1:])
            return self.fit(f"{name}({parts})", whole)
        first, *rest = (self.model(x, sign) for x in tree[1:])
        if name == "not":
            return f"({first} == 0)"
        if not rest:
            return self.fit(f"-{first}", whole)
        second = rest[0]
        if name in COMPARE:
            return f"({first} {name} {second})"
        if name in ("shl", "shr"):
            second = f"min({second} & 65535, 16)"
        if sign and name in ("/", "mod"):
            return self.fit(f"{'div' if name == '/' else 'rem'}({first}, {second})", 4)
        signs = {"and": "&", "or": "|", "xor": "^", "/": "//", "mod": "%"}
        signs = {**signs, "shl": "<<", "shr": ">>"}
        return self.fit(f"{first} {signs.get(name, name)} {second}", whole)

    def fit(self, value, kind):
        """The value in as many bits as this kind has"""
        bits = 16 if kind in (2, 4) else 8
        if kind > 2:
            return f"wrap({value}, {bits})"
        return f"({value} & {(1 << bits) - 1})"

    def given(self, tree, kind):
        """The tree in Python for a place of this kind"""
        value = self.model(tree)
        return self.fit(value, kind) if kind else value

    def element(self, kind, depth, calls):
        share = self.random.random() if kind else 1
        if self.tables and kind < 3 and share < 0.2:
            name = self.random.choice(list(self.tables))
            fast, python = self.masked(depth, calls)
            key, own = self.tables[name]
            return "text", f"{name}[{fast}]", f"{key}[{python}]", own
        if self.strings and kind < 3 and share < 0.3:
            name = self.random.choice(list(self.strings))
            return "text", f"length({name})", f"len(S['{self.strings[name][0]}'])", 1
        lists = [name for name, (_, _, own) in self.lists.items() if own == kind]
        if lists and (kind > 2 or share < 0.7 or not kind):
            name = self.random.choice(lists)
            fast, python = self.masked(depth, calls, 31)
            return (
                "text",
                self.part(name, fast),
                f"W['{self.lists[name][0]}'][{python}]",
                kind,
            )
        if self.pages and share < 0.5:
            name, key = self.random.choice(self.pages)
            fast, python = self.place(256, depth, calls)
            return "text", f"{name}[{fast}]", f"read({python}, '{key}')", 1
        name = self.random.choice(list(self.arrays))
        at, size = self.arrays[name]
        fast, python = self.place(size, depth, calls)
        return "text", f"{name}[{fast}]", f"at(M, {at}, {python})", 1

    def place(self, size, depth, calls):
        """An index for an array of bytes. That of a long one may be a word."""
        if size < 256:
            return self.masked(depth, calls)
        if size > 256 and self.chance(0.5):
            index = "and", ("cast", 2, self.tree(2, depth, calls)), ("number", size - 1)
            return self.show(index), self.model(index)
        if size > 256:
            index = "cast", 1, self.tree(1, depth, calls)
            return self.show(index), self.model(index)
        tree = self.tree(1, depth, calls)
        if not self.varies(tree):
            # A number has to be inside.
            tree = "cast", 1, tree
        return self.show(tree), self.given(tree, 1)

    def varies(self, tree):
        if tree[0] in ("number", "variable", "text"):
            return tree[0] != "number"
        return any(map(self.varies, tree[2:] if tree[0] == "cast" else tree[1:]))

    def masked(self, depth, calls, mask=15):
        index = "and", ("cast", 1, self.tree(1, depth, calls)), ("number", mask)
        return self.show(index), self.model(index)

    def call(self, kind, depth=0, calls=99):
        """Call a procedure with a result that fits this kind, or any one for None."""
        choice = [
            p
            for p in self.procs[:calls]
            if kind is None or p[2] == 0 or kind and p[2] is not None
        ]
        if not choice:
            return None
        name, kinds, gives, key = self.random.choice(choice)
        given = [self.tree(k, depth + 1, calls) for k in kinds]
        fast = f"{name}({self.comma().join(map(self.show, given))})"
        values = (self.given(tree, k) for tree, k in zip(given, kinds))
        return "text", fast, f"{key}({', '.join(values)})", gives

    # Each of these returns the text in FAST and in Python.

    def simple(self):
        tree = self.leaf(1)
        return self.show(tree), self.given(tree, 1)

    def value(self, depth=0, calls=99, kind=1):
        tree = self.tree(kind, depth, calls)
        return self.show(tree), self.given(tree, kind)

    def comparison(self, calls, depth=0):
        kind = self.random.choice((1, 1, 2, 3, 4))
        left = self.tree(kind, depth, calls)
        if self.chance(0.15):
            return "not", left
        right = self.leaf(kind) if self.chance(0.6) else self.tree(kind, depth, calls)
        return self.random.choice(list(COMPARE)), left, right

    def test(self):
        if self.chance(0.15):
            tree = self.tree(1, 1)
        else:
            tree = self.comparison(99, 1)
            while self.chance(0.3):
                tree = self.random.choice(("and", "or")), tree, self.condition()
        return self.show(tree), self.model(tree)

    def condition(self):
        """What may stand behind AND and OR in a condition"""
        return self.leaf(0) if self.chance(0.2) else self.comparison(0, 1)

    # Statements

    def declare(self, depth, given=None, kind=1):
        # Another procedure may use the same name.
        self.names -= self.chance(0.1) and self.scope not in ("", "main")
        name = self.name()
        while self.taken(name):
            name = self.name()
        fast, python = given or self.value(kind=kind)
        key = self.scope + name
        self.write(
            depth, f"{self.TYPES[kind]} {name} = {fast}", f"V['{key}'] = {python}"
        )
        self.own.add(name)
        self.variables[kind].append((name, key))
        return name, key

    def taken(self, name):
        shared = sum(self.shared, []) + self.pages + self.procs
        names = {x[0] for x in shared} | self.own | self.records
        others = self.arrays, self.tables, self.consts, self.lists, self.strings
        return name in names.union(*others)

    def assign(self, depth):
        kind = self.random.choice((0, 1, 1, 1, 2, 2, 3, 4))
        names = [x for x in self.variables[kind] if x not in self.kept]
        share = self.random.random()
        if self.strings and share < 0.12:
            return self.text(depth)
        if share < 0.3 or not names:
            return self.assign_element(depth)
        name, key = self.random.choice(names)
        tree, sign = self.tree(kind), ""
        if kind and self.chance(0.4):
            tree = self.tree(kind, 1)
            if self.chance(0.5):
                tree = self.leaf(kind)
            sign = self.random.choice("+-*/")
            if sign == "/":
                tree = "number", self.random.choice((1, 3, 10, 127))
        gap = self.random.choice(("", " "))
        fast = f"{name}{gap}{sign}={gap}{self.show(tree)}"
        if sign:
            tree = sign, ("variable", name, key, kind), ("alone", tree)
        self.write(depth, fast, f"V['{key}'] = {self.given(tree, kind)}")

    def assign_element(self, depth):
        # An index stands twice for += and the like.
        sign = self.random.choice("+-*") if self.chance(0.3) else ""
        calls, kind, page = 0 if sign else 99, 1, None
        if self.lists and self.chance(0.4):
            name = self.random.choice(list(self.lists))
            kind = self.lists[name][2]
            sign = sign if kind else ""
            fast, python = self.masked(1, calls, 31)
            old = f"W['{self.lists[name][0]}'][place]"
            put = f"{old} = new"
        elif self.pages and self.chance(0.3):
            name, key = self.random.choice(self.pages)
            fast, python = self.place(256, 1, calls)
            # The value may also turn the page.
            page = f"place = place, V['{key}']"
            old, put = "at(M, place[1], place[0])", "put(M, place[1], place[0], new)"
        else:
            name = self.random.choice(list(self.arrays))
            at, size = self.arrays[name]
            fast, python = self.place(size, 1, calls)
            old, put = f"at(M, {at}, place)", f"put(M, {at}, place, new)"
        tree = self.tree(kind, 1 if sign else 0)
        value = self.show(tree)
        if sign:
            tree = sign, ("text", "", old, kind), ("alone", tree)
        new = self.given(tree, kind)
        # The value may change what the index depends on.
        self.python.append("    " * depth + f"place = {python}")
        if page:
            self.python.append("    " * depth + page)
        place = self.part(name, fast)
        self.write(depth, f"{place} {sign}= {value}", f"new = {new}")
        self.python.append("    " * depth + put)

    def text(self, depth):
        """Change a string, within its length and its limit."""
        name = self.random.choice(list(self.strings))
        key, size = self.strings[name]
        kind, i = self.random.random(), self.random.randrange(size)
        text = f"S['{key}']"
        if kind < 0.1:
            return self.write(depth, f"clear_string({name})", f"{text}.clear()")
        fast, python = self.value()
        if kind < 0.6:
            # The value may call something that makes the string longer.
            other = self.declare(depth, (fast, python))
            self.write(
                depth, f"if length({name}) < {size}", f"if len({text}) < {size}:"
            )
            last = f"append({name}, {other[0]})", f"{text}.append(V['{other[1]}'])"
        else:
            self.write(depth, f"if length({name}) > {i}", f"if len({text}) > {i}:")
            names = [x for x in self.variables[1] if x not in self.kept]
            if names and kind < 0.8:
                target, other = self.random.choice(names)
                last = (
                    f"{target} = {name}[{i}] + 1",
                    f"V['{other}'] = {text}[{i}] + 1 & 255",
                )
            else:
                fast, python = self.simple()
                last = f"{name}[{i}] = {fast}", f"{text}[{i}] = {python}"
        self.write(depth + 1, *last)
        self.write(depth, "end")

    def turn(self, depth):
        name, key = self.random.choice(self.pages)
        # The next segment has other arrays, which a page that it knows must not show.
        known = self.lasting.get(key, self.arrays)
        found = [x for x in self.whole() if x[0] in known]
        array, (at, size) = self.random.choice(found)
        self.write(depth, f"{name} = {array}", f"V['{key}'] = {at}")
        if size > 256 and self.chance(0.7):
            self.write(depth, f"{name} += 1", f"V['{key}'] += 1")

    def count(self, depth):
        """A FOR loop, with a new counter or an old one."""
        names = [x for x in self.variables[1] if x not in self.kept + self.shared[1]]
        if names and self.chance(0.4):
            name, key = self.random.choice(names)
        else:
            name = self.name()
            while self.taken(name):
                name = self.name()
            key = self.scope + name
            self.own.add(name)
        first, last = (("cast", 1, self.tree(1, i)) for i in (3, 0))
        counter = 1
        if self.chance(0.7):
            n = self.random.choice((0, 3, 128, 250))
            if (name, key) not in self.variables[1] and self.chance(0.4):
                n, counter = self.random.choice((253, 300, 65529)), 2
            first, last = (("number", n + self.random.randrange(6)) for _ in "ab")
            if counter == 2 and max(first[1], last[1]) < 256:
                counter = 1
        (a, x), (b, y) = ((self.show(tree), self.model(tree)) for tree in (first, last))
        word, end, step = self.random.choice(
            (("to", "1", ""), ("downto", "-1", ", -1"))
        )
        self.write(depth, f"for {name} = {a} {word} {b}", f"V['{key}'] = {x}")
        self.python.append(
            "    " * depth
            + f"for V['{key}'] in range(V['{key}'], ({y}) + {end}{step}):"
        )
        self.python.append("    " * (depth + 1) + "step()")
        if (name, key) not in self.variables[counter]:
            self.variables[counter].append((name, key))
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
            counted = "variable", name, key, 1
            if self.chance(0.4):
                # The condition gives its sign to both sides.
                tree = "or", ("<", counted, ("number", step)), self.condition()
                fast, python = self.show(tree), self.model(tree)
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
        if self.gives is not None:
            fast, python = self.value(kind=self.gives)
            self.write(depth, f"return {fast}", f"return {python}")
        elif self.scope == "main":
            self.write(depth, "restart", "return")
        else:
            self.write(depth, "return", "return")

    def block(self, depth, count):
        visible = list(map(len, self.variables))
        self.python.append("    " * depth + "pass")
        for _ in range(count):
            if self.assembler.random() < 0.07:
                # It leaves nothing behind but another PAGE.
                self.write(depth, assembly(self.assembler, "A7"), "pass")
            kind = self.random.random()
            if kind < 0.15 and self.names < 60:
                self.declare(depth, kind=self.random.randrange(5))
            elif kind < 0.5 or depth > 4:
                self.assign(depth)
            elif kind < 0.6 and self.pages:
                self.turn(depth)
            elif kind < 0.7 and self.procs:
                self.write(depth, *self.call(None)[1:3])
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
            for names, count in zip(self.variables, visible):
                del names[count:]

    def procedure(self):
        name, self.gives, self.own = f"{self.name()}_", None, set()
        if self.chance(0.6):
            self.gives = self.random.randrange(5)
        key = (self.starts[-1] if self.starts else "") + name
        self.scope = key
        kinds = [self.random.randrange(5) for _ in range(self.random.randint(0, 3))]
        parameters = [self.name() for _ in kinds]
        self.own.update(parameters)
        result = "" if self.gives is None else f": {self.TYPES[self.gives]}"
        given = ", ".join(f"{p}: {self.TYPES[k]}" for p, k in zip(parameters, kinds))
        self.write(
            0,
            f"proc {name}({given}){result}",
            f"def {key}({', '.join(parameters)}):",
        )
        self.python.append("    step()")
        for p, k in zip(parameters, kinds):
            self.python.append(f"    V['{key + p}'] = {p}")
            self.variables[k].append((p, key + p))
        many = len(self.arrays) + len(self.lists) + len(self.strings) + self.rows
        own_row = many < (9 if self.starts else 6) and self.chance(0.2) and self.row()
        self.block(1, self.random.randint(1, 4))
        if self.gives is not None:
            self.leave(1)
        self.write(0, "end")
        if own_row:
            del self.arrays[own_row]
        self.variables = list(map(list, self.shared))
        self.procs.append((name, kinds, self.gives, key))

    def row(self):
        """An array of the procedure, which gets its values each time"""
        name, size, n = self.name(), self.random.choice((16, 100)), self.byte()
        at = (28 if self.starts else 12) + self.rows
        self.rows += 1
        self.write(
            1,
            f"byte {name}[{self.literal(size)}] = {n}",
            f"M[{at}][:{size}] = [{n}] * {size}",
        )
        self.arrays[name] = at, size
        return name

    def main(self):
        self.gives, self.own, self.scope = (None, 1)[self.last], set(), "main"
        result = ": byte" if self.last else ""
        start = self.starts[-1] if self.starts else ""
        self.write(0, f"proc main(){result}", f"def main_{start}():")
        # RAM holds anything at first.
        name, key = self.declare(1, ("0", "0"))
        for field, other, kind in self.fields:
            tree = self.number(kind)
            self.write(1, f"{field} = {self.show(tree)}", f"V['{other}'] = {tree[1]}")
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
        for array, (other, size, kind) in self.fresh_lists.items():
            first = {0: f"{name} < 7", 3: f"sbyte({name})", 4: f"integer({name})"}
            place = f"{self.part(array, name)} = {first.get(kind, name)}"
            self.fast += [f"if {name} < {size}", place, "end"]
            value = "i" if kind else "i < 7"
            self.python.append(
                f"        W.setdefault('{other}', [0] * 256)[i] = {value}"
            )
        self.fast += [f"{name} += 1", f"if {name} == 0", "break", "end", "end"]
        self.block(1, self.random.randint(2, 8))
        total, key = self.declare(1)
        for kind, names in enumerate(self.variables):
            for name, other in names:
                fast = f"{total} += byte({name})"
                python = f"V['{key}'] += V['{other}'] & 255"
                if kind in (2, 4):
                    fast += f" xor byte({name} shr 8)"
                    python += f" ^ V['{other}'] >> 8 & 255"
                self.write(1, fast, python)
        if self.last:
            self.write(1, f"return {total}", f"return V['{key}'] & 255")
        else:
            # The next segment finds the sum in a variable that it knows.
            name, other = self.shared_sum
            self.write(1, f"{name} = {total}", f"V['{other}'] = V['{key}'] & 255")
            self.write(1, "restart")
        self.write(0, "end")


def assembly(chance, cell):
    """One line of instructions, with their result in this cell at the end"""
    steps = []
    for _ in range(chance.randint(1, 9)):
        name = chance.choice("ADDI XORI ANDI ORI ADDK SUBK ADD PAGE ST SUB".split())
        if name in ("ADDK", "SUBK"):
            name += f" {chance.randint(1, 4)}"
        elif name in ("ADD", "SUB", "ST"):
            # A7 is free between two statements.
            name += " A7"
        elif name != "PAGE":
            n = chance.randrange(256)
            name += chance.choice((f" {n}", f" ${n:02X}", f"  ${n:x}"))
        steps.append(chance.choice((name, name.lower())))
    line = chance.choice((" | ", "|", "  |")).join([*steps, f"ST {cell}"])
    return f"asm {line}" + chance.choice(("", " // a | b", "   "))


# Files for programs that import. Their variables have first values before and behind
# procedures.
COUNTER = """// A file with everything that others may use
const first_step = 3
byte count_all = 5
word sum_all = 1000
table steps_of = 1, 2, 40
byte seen_all[4]
export proc count_up(): byte
count_all += first_step
seen_all[1] = count_all
return count_all + steps_of[2]
end
export proc add_up(n: word)
word old = sum_all
sum_all = old + n
end
"""
TWICE = """import "counter.fast"
byte own_all = 7
export proc count_twice(): byte
byte before = count_up()
own_all += before
add_up(count_up())
return own_all
end
"""


def in_files(chance, program):
    """The same program in three files or more, and what its result grows by"""
    lines = program.text.split("\n")
    starts = [i for i, line in enumerate(lines) if line.lstrip().startswith("proc ")]
    names = [lines[i].split()[1].split("(")[0] for i in starts]
    files = {"lib/counter.fast": COUNTER, "lib/twice.fast": TWICE}
    heads = ['import "lib/twice.fast"']
    first = next(
        (i for i, line in enumerate(lines) if line.split()[:1] == ["segment"]),
        starts[names.index("main")],
    )
    cuts = [i for i in [*starts[1:], first] if starts[0] < i <= first]
    if cuts:
        # Another file has the variables and some of the procedures.
        k = chance.choice(cuts)
        own = "\n".join(lines[:k])
        files["own.fast"] = re.sub(r"(?m)^(\s*)proc ", r"\1export proc ", own) + "\n"
        heads.append('import "own.fast"')
        lines = lines[k:]
    more = 0
    if names.count("main") == 1:
        lines = [re.sub(r"^(\s*)proc main\(", r"\1proc run_all(", x) for x in lines]
        lines += ["proc main(): byte", "byte result = run_all()"]
        lines += ["result += count_twice() + byte(sum_all)", "return result", "end"]
        more = 7 + 48 + 1051 & 255
    return "\n".join([*heads, "byte last_all = 9", *lines]) + "\n", files, more


def programs(seeds):
    for seed in seeds:
        program = Program(seed)
        try:
            yield seed, program, program.result()
        except Endless:
            pass


HEAD = """byte arr[16]
byte g = 1
word words_[8]
string text[4]
page p = arr
table tab = 1, 2
proc f(n: byte): byte
return n
end
proc q()
end
"""

# It needs every procedure of the library.
LIBRARY = """string text[8]
word list[4]
proc digits(n: word)
    word unit = 10000
    while unit != 0
        append(text, byte(n / unit mod 10) or 48)
        unit = unit / 10
    end
end
proc main(): byte
    word a = 123
    byte b = 45
    clear_string(text)
    list[1] = a * b xor a
    list[2] = (list[1] shl 3) + (list[1] shr 5)
    digits(list[2])
    return text[0] + text[1] + text[2] * 2 - text[4] + length(text)
end
"""


def chain(size):
    """Procedures that call the one before, down to the first."""
    first = "proc p0(a)\nn += a\nend\n"
    return [first] + [f"proc p{i}(a)\np{i - 1}(a)\nend\n" for i in range(1, size)]


class Wide:
    """A random program with LONG, FIXED and DECIMAL, for the Python compiler to check.

    An expression keeps to one type. Conversions and comparisons lead to the others.
    """

    TYPES = "long", "fixed", "decimal", "word", "integer", "byte"

    # What the last lines return about a value of each type
    SUMS = {
        "long": "word({0}) + word({0} shr 16) * 7",
        "fixed": "word(integer({0})) * 7 + word(integer(({0} mod 0.25) * 16384.0 * 4.0))",
        "decimal": "word({0} mod 65521) + digit({0}, 13)",
        "word": "{0}",
        "integer": "word({0})",
        "byte": "word({0})",
    }

    def __init__(self, seed):
        self.random = random.Random(seed)
        self.others = random.Random(-seed)
        self.lines, self.count, self.procs, self.scope = [], 0, [], []
        pick = self.random.choice
        # Places in arrays by the types that they have
        self.arrays = {}
        for kind in self.TYPES[:3]:
            if self.random.random() < 0.3:
                self.lines.append(f"{kind} {kind[0]}_rows[10]" + pick(("", " = 0")))
                self.arrays[f"{kind[0]}_rows[{{}}]"] = kind
        if self.random.random() < 0.5:
            kinds = self.random.sample(self.TYPES, self.random.randint(1, 6))
            row = ", ".join(f"{kind[0]}{i}: {kind}" for i, kind in enumerate(kinds))
            self.lines.append(f"record cells[10]({row})")
            for i, kind in enumerate(kinds):
                self.arrays[f"cells[{{}}].{kind[0]}{i}"] = kind
        for kind in self.TYPES:
            self.declare(self.number, kind)
        self.shared = list(self.scope)
        for _ in range(self.random.randint(0, 2)):
            name = self.name("p")
            kinds = [pick(self.TYPES) for _ in range(self.random.randint(1, 3))]
            gives = pick(self.TYPES)
            own = [(self.name(), kind) for kind in kinds]
            row = ", ".join(f"{x}: {kind}" for x, kind in own)
            self.lines.append(f"proc {name}({row}): {gives}")
            self.scope = self.shared + own
            self.block(self.random.randint(1, 3))
            self.lines += [f"return {self.value(gives)}", "end"]
            self.procs.append((name, kinds, gives))
        self.scope = list(self.shared)
        self.lines.append("proc main(): byte")
        if self.arrays:
            self.lines.append("for k = 0 to 9")
            for place, kind in self.arrays.items():
                more = {"long": " * 98765", "fixed": " * 1.5", "decimal": " * 98765"}
                value = f"{kind}(k){more.get(kind, '')}"
                self.lines.append(f"{place.format('k')} = {value}")
            self.lines.append("end")
        self.block(self.random.randint(2, 5))
        self.lines.append("word sum = 0")
        for name, kind in self.scope:
            self.lines.append(f"sum = sum * 3 + {self.SUMS[kind].format(name)}")
        self.lines += ["return byte(sum) + byte(sum shr 8)", "end", ""]
        self.text = "\n".join(self.lines)

    def name(self, letter="v"):
        self.count += 1
        return f"{letter}{self.count}"

    def number(self, kind):
        pick, edge = self.random.choice, self.random.random() < 0.5
        if kind == "long":
            wide = self.random.randrange(-(2**31), 2**31)
            return str(pick((0, 1, -1, 65536, 2**31 - 1, 1 - 2**31)) if edge else wide)
        if kind == "fixed":
            some = self.random.randrange(-8000, 8000) * pick((1, 1, 4000)) / 1000
            ends = "0.5", "-1.0", "0.0", "0.00002", "-32768.0", "32767.99999", "-255.99"
            return pick(ends) if edge else f"{some:.3f}"
        if kind == "decimal":
            some = self.random.randrange(10 ** self.random.randint(1, 16))
            return str(pick((0, 1, 9, 10**15, 10**16 - 1)) if edge else some)
        low, high = {"word": (0, 65535), "integer": (-32767, 32767), "byte": (0, 255)}[
            kind
        ]
        return str(pick((low, high, 1)) if edge else self.random.randint(low, high))

    def value(self, kind, depth=0):
        """An expression of a type. The compilers check what only has numbers in it, so
        there is a variable in each."""
        pick, share = self.random.choice, self.random.random()
        if depth > 1 or share < 0.25:
            return pick([x for x, own in self.scope if own == kind])
        places = [x for x, own in self.arrays.items() if own == kind]
        if places and self.random.random() < 0.2:
            return self.place(pick(places))
        a = self.value(kind, depth + 1)
        b = self.number(kind) if pick((0, 1)) else self.value(kind, depth + 1)
        if share < 0.35:
            calls = [x for x in self.procs if x[2] == kind]
            if calls:
                name, kinds, _ = pick(calls)
                return f"{name}({', '.join(self.value(x, depth + 1) for x in kinds)})"
        if share < 0.5:
            return self.converted(kind, depth + 1)
        if share < 0.6:
            return f"{pick(('min', 'max'))}({a}, {b})"
        if kind == "decimal":
            if share < 0.8:
                return f"({a}) {pick(('/', 'mod'))} {pick((3, 10, 7777, 10**12))}"
            return f"({a} {pick('+-*')} {b})"
        if kind == "fixed":
            if share < 0.7:
                return f"({a}) / {pick(('0.5', '-3.25', '7.0'))}"
            if share < 0.8:
                return pick(
                    (f"abs({a})", f"-({a})", f"({a}) mod {pick(('0.3', '9.0'))}")
                )
            return f"({a} {pick('+-*')} {b})"
        if share < 0.7:
            return f"({a}) {pick(('/', 'mod'))} {pick((3, 10, 100, 127))}"
        if share < 0.8 and kind in ("long", "integer"):
            return pick((f"abs({a})", f"-({a})"))
        if share < 0.87:
            return f"(({a}) {pick(('shl', 'shr'))} {self.random.randrange(12)})"
        return f"({a} {pick(('+', '-', '*', 'and', 'or', 'xor'))} {b})"

    def place(self, pattern):
        """An element of an array, or a field of one"""
        index = self.random.choice([x for x, own in self.scope if own == "byte"])
        index = f"{index} and 7" if self.random.random() < 0.5 else ""
        return pattern.format(index or self.random.randrange(10))

    def converted(self, kind, depth):
        others = {
            "long": ("integer", "word", "byte", "fixed"),
            "fixed": ("integer", "byte", "long"),
            "decimal": ("word", "byte"),
            "word": ("long", "byte", "decimal"),
            "integer": ("long", "fixed", "byte"),
            "byte": ("word", "long", "decimal"),
        }
        if kind == "byte" and self.random.random() < 0.3:
            return f"digit({self.value('decimal', depth)}, {self.random.randrange(16)})"
        if kind == "long" and self.random.random() < 0.2:
            a, b = (self.value("integer", depth) for _ in "ab")
            part = self.random.choice(("", " / 4096", " mod 100"))
            return f"(long({a}) * long({b}){part})"
        return f"{kind}({self.value(self.random.choice(others[kind]), depth)})"

    def condition(self):
        kind = self.random.choice(self.TYPES)
        sign = self.random.choice(("==", "!=", "<", "<=", ">", ">="))
        one = f"{self.value(kind, 1)} {sign} {self.value(kind, 1)}"
        if self.random.random() < 0.25:
            one += f" {self.random.choice(('and', 'or'))} {self.condition()}"
        return one

    def declare(self, how, kind=None):
        kind = kind or self.random.choice(self.TYPES)
        value, name = how(kind), self.name()
        self.lines.append(f"{kind} {name} = {value}")
        self.scope.append((name, kind))

    def block(self, size, depth=0):
        for _ in range(size):
            if self.others.random() < 0.15:
                pick = self.others.choice
                self.lines.append(
                    pick(('print "AB"', 'print 5, "C", 7: 3', 'write "Q"', "asm IO"))
                )
            share, known = self.random.random(), len(self.scope)
            if share < 0.2 and depth < 2:
                self.lines.append(f"if {self.condition()}")
                self.block(self.random.randint(1, 2), depth + 1)
                del self.scope[known:]
                if self.random.random() < 0.4:
                    self.lines.append("else")
                    self.block(1, depth + 1)
                    del self.scope[known:]
                self.lines.append("end")
            elif share < 0.3 and depth < 2:
                self.lines.append(f"for {self.name('i')} = 1 to 3")
                self.block(self.random.randint(1, 2), depth + 1)
                del self.scope[known:]
                self.lines.append("end")
            elif share < 0.45 and depth == 0:
                self.declare(self.value)
            elif share < 0.55 and self.arrays:
                pattern, kind = self.random.choice(list(self.arrays.items()))
                sign = self.random.choice(("=", "+=", "-=", "*="))
                place = self.place(pattern)
                self.lines.append(f"{place} {sign} {self.value(kind)}")
            elif self.scope:
                name, kind = self.random.choice(self.scope)
                sign = self.random.choice(("=", "=", "+=", "-=", "*="))
                self.lines.append(f"{name} {sign} {self.value(kind)}")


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
                try:
                    made = selfhost.compile_and_run(program.text, seed, by=by)
                except selfhost.Error as error:
                    # The code of one statement does not fit a page, or there are too
                    # many variables.
                    self.assertIn(error.code, (2, 13), program.text)
                    return False
                self.assertEqual(made["result"], result, program.text)
            if seed % 4 == 1:
                go = selfhost.compile_and_go(program.text, seed)[0]
                self.assertEqual(go, result, program.text)
            if seed % 4 == 0:
                try:
                    self.assertEqual(on_host(program.text), result, program.text)
                except ValueError as error:
                    # Its code is larger there, and so are its frames.
                    self.assertRegex(str(error), "exceeds 16 KiB|zero exhausted")
            return True

        selfhost.generation(2)
        with ThreadPoolExecutor(6) as pool:
            done = list(pool.map(check, programs(range(300))))
        self.assertGreater(sum(done), 270)

    def test_circuit(self):
        """From power-on to the result with one cassette, and a recording from Reset."""
        selfhost.generation(2)
        made = selfhost.compile_and_run(GCD, by=2, kib=selfhost.LEAST)
        steps = made["stops"][2].instructions + 8

        def replay(by):
            # Up to the last word of the compiler, behind the answer.
            stops = selfhost.compile_and_run(GCD, by=by, kib=selfhost.LEAST)["stops"]
            tape = selfhost.input_tape(GCD, by)
            return selfhost.replay(tape, stops[1].instructions, [selfhost.NO])

        with ThreadPoolExecutor(5) as pool:
            runs = [pool.submit(replay, by) for by in (1, 2)]
            for text in (SEGMENTS, LIBRARY):
                runs.append(pool.submit(selfhost.on_circuit, text, selfhost.LEAST))
            runs.append(pool.submit(selfhost.replay, made["tape"], steps))
            for run in runs:
                self.assertIsNone(run.result())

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

    def test_two_cassettes(self):
        """The source lies on a cassette of its own, and the Iskra asks for both."""
        source = selfhost.source_zones(GCD)
        want = selfhost.compile_and_run(GCD, execute=False)["tape"]
        asked = ["SOURCE TAPE\r\n", "COMPILER TAPE\r\n", "NEW TAPE Y/N"]
        stops, tape = selfhost.two_cassettes(source, kib=selfhost.LEAST)
        self.assertEqual([s.shown for s in stops], [*asked, "OK", ""])
        self.assertEqual(stops[-1].pc, selfhost.STOP)
        self.assertEqual(tape, want)
        stops, tape = selfhost.two_cassettes(
            source, answer=selfhost.NO, kib=selfhost.LEAST
        )
        self.assertEqual([s.shown for s in stops], [*asked, ""])
        self.assertEqual(stops[-1].pc, selfhost.STOP)
        self.assertEqual(tape, selfhost.generation(1) + want)
        # What lies behind the compiler now is no source.
        self.assertEqual(self.shown(tape), asked[0])

    def test_project(self):
        """A project can bring the source along on its cassette."""
        spec = next(x for x in lessons() if x["entry"] == "compiler.fast")
        project = build(spec)
        self.assertEqual(bytes(project["debug"]["tape"]), selfhost.input_tape(GCD))
        done = project["segments"][-1]["debug"]["done"]
        ram = bytearray(spec["kib"] * 1024)

        def run(project, key):
            given = [project[k] for k in ("bytes", "kind")]
            settings = dict(contacts=[key], boot=project["debug"])
            return execute(*given, bytearray(ram), 8192, done, **settings)[2]

        self.assertEqual(run(project, selfhost.YES), b"NEW TAPE Y/NOK")
        with self.assertRaisesRegex(ValueError, "started another one"):
            run(project, selfhost.NO)
        shown = 'PROC MAIN\nPRINT "ИСКРА"\nEND\n'
        files = dict(spec["files"], **{"shown.fast": shown})
        project = build(dict(spec, data="shown.fast", files=files))
        self.assertEqual(bytes(project["debug"]["tape"]), selfhost.input_tape(shown))
        self.assertIn(b"\x69", selfhost.source_zones(shown))
        own = build(dict(spec, data=spec["entry"]))
        whole = selfhost.input_tape(selfhost.source())
        self.assertEqual(bytes(own["debug"]["tape"]), whole)
        # A text brings what it imports.
        files = {"lib/twice.fast": TWICE, "lib/counter.fast": COUNTER, **files}
        files["shown.fast"] = 'import "lib/twice.fast"\n' + START + "return 1\nend\n"
        project = build(dict(spec, data="shown.fast", files=files))
        tape = selfhost.input_tape(in_order("shown.fast", files).values())
        self.assertEqual(bytes(project["debug"]["tape"]), tape)
        plain = dict(entry="a.fast", files={"a.fast": START + "return 1\nend\n"})
        for change, error in (
            (dict(data="b.fast"), "missing data file"),
            (dict(data="a.fast"), "needs the unharvard target"),
        ):
            with self.assertRaisesRegex(ValueError, error):
                build(dict(plain, **change))

    def test_segments(self):
        """They share variables, and the last one ends the program."""
        for by in (1, 2):
            made = selfhost.compile_and_run(SEGMENTS, by=by, kib=selfhost.LEAST)
            self.assertEqual(made["result"], 95 + 9 + 2)
            self.assertEqual(len(programs_on(made["tape"])), 2)
        self.assertEqual(on_host(SEGMENTS), 95 + 9 + 2)

    def test_language(self):
        """What one program does with words, products, shifts, bits and strings"""
        start = "byte a = 200\nbyte b = 9\nword w = 50000\nword v = 77\n"
        head = "word list[128]\nbyte long[1024]\nstring text[4]\n"
        head += "table steps = 4, 5, 7, 11\n"
        head += "table below: sbyte = -128, 127, -1, 0b11,\n -0x10\n"
        head += "record spot(x: byte, // across\n y: word)\n"
        head += "proc rows(n: byte): byte\nbyte row[4] = 2\nword sums[3]\n"
        head += (
            "row[n] += n\nsums[1] = 300 + row[n]\nreturn row[n] + sums[1] / 100\nend\n"
        )
        head += "proc place(n: byte): byte\nrecord spot(x: byte)\nspot.x = n + 2\nreturn spot.x\nend\n"
        head += "proc wide(n: word, m: byte): word\nreturn n * m\nend\n"
        cases = {
            # Arithmetic has 16 bits, and a place keeps what fits.
            "w = a + a\nreturn byte(w shr 8)": 1,
            "w = byte(a + a) + 0\nreturn byte(w shr 8)": 0,
            "w = word(a) + a + 0\nreturn byte(w shr 8)": 1,
            "if byte(a + a) > 200\nreturn 1\nend\nreturn 2": 2,
            "if a + a > 300\nreturn 1\nend\nreturn 2": 1,
            "w = a * a\nreturn byte(w shr 8)": 156,
            "return a * a": 64,
            "return (a + a) / 4 + (a - 201) / 1000": 165,
            "b = w\nreturn b": 80,
            "return a / b + a mod b": 24,
            "return byte(w / v) + byte(w mod v)": 164,
            "w += 15535\nw += 1\nif w == 0\nreturn 7\nend\nreturn 8": 7,
            "w -= 50001\nreturn byte(w shr 9)": 127,
            "return byte(w shl 1 shr 12)": 8,
            "return byte(w shr 16) + byte(w shl 99) + b shr 1": 4,
            "v = 8\nreturn byte(w shr v)": 195,
            "return -b": 247,
            "return not b + not (a == 1) + not not a": 2,
            "return (a and b) + (a or b) - (a xor b)": 16,
            "w = w and 4095 or v xor 1\nreturn byte(w)": 92,
            "return (a > b) + (w >= 50000) + (v < b)": 2,
            # An element goes to the variable that had its index.
            "b = 2\nb = steps[b]\nreturn b": 7,
            "b = 2\nb = steps[b] + 1\nreturn b": 8,
            "b = 1\nb = steps[b + 1] - steps[b]\nreturn b": 2,
            "v = 3\nv = steps[v]\nreturn v": 11,
            "b = 5\nlong[5] = 6\nb = long[b]\nreturn b": 6,
            "w = below[0] + below[1]\nreturn (w shr 8) + below[4] + (below[2] < 0)": 240,
            "return rows(1) * 10 + rows(1)": 66,
            "const k = 3\nconst m = 1000\nconst long = -2\nreturn m / k + long": 75,
            # A counter holds any limit.
            "v = 0\nfor i = 1 to 300\nv += i\nend\nreturn v / 256": 176,
            "v = 0\nfor i = w downto w - 9\nv += i mod 7\nend\nreturn v": 36,
            "v = 0\nfor i = 250 to 255\nv += i\nend\nreturn v / 8": 189,
            "v = 0\nfor i = 1 to b\nif i == 3\ncontinue\nend\nif i == 7\nbreak\n"
            "end\nfor j = i downto 1\nv += j\nend\nend\nreturn v": 50,
            "v = 5\nfor i = b to 3\nv = 0\nend\nreturn v": 5,
            "list[b] = w\nlist[b] += 1\nreturn byte(list[b] / 256) + byte(list[b])": 20,
            "w = 700\nlong[w] = 5\nlong[w] *= 3\nreturn long[700]": 15,
            "w = wide(wide(2, 1) + 298, 3)\nreturn byte(w / 10)": 90,
            # A call may stand in a later argument of the same procedure.
            "w = wide(b, wide(2, wide(3, 4)))\nreturn w": 216,
            "w = wide(b, max(3, min(v, wide(1, 5)))) + wide(1, wide(1, 1))\nreturn w": 46,
            "b = max(1, max(b, min(3, max(2, b))))\nreturn b": 9,
            # Numbers with other bases, and lines that go on
            "w = 0xFf_01 - 0XFF00 + 0b1_01 + 1_0\nreturn w": 16,
            "w = wide(3, // three\n\n  4)\nreturn w": 12,
            # The smaller and the greater number, with a sign if one of both has it
            "integer i = -5\nsbyte s = -3\nreturn min(i, w) + max(s, i) + 20": 97,
            "return byte(min(w, 40000) shr 8) + max(-b, -20)": 147,
            "return min(-1, w mod 255)": 255,
            "return isqrt(w) + isqrt(65535) - isqrt(b)": 219,
            # The fields of a record are variables.
            "spot.x = 7\nspot.y = 1000\nspot.y += spot.x\nreturn spot.y - 990 + place(1)": 20,
            "spot.x = 2\nfor spot.y = 1 to 3\nspot.x *= spot.x\nend\nreturn spot.x - spot.y": 253,
            "record spot(z: sbyte)\nbyte x = 4\nspot.z = -1\nreturn spot.z + x": 3,
            "record one(p: page)\none.p = long\none.p[7] = 5\nreturn long[7]": 5,
            # What a later argument has given waits while a word goes to its parameter.
            "return wide(3, byte(wide(2, 5))) + wide(b, steps[byte(wide(1, 1))])": 75,
            # The index of a large array may be a word, and the next line counts too.
            "v = 1\nlong[v] = 9\nw = 0\nv = 700\nreturn v shr 8": 2,
            # Numbers move by any number of places.
            "w = 256 shl 4\nreturn w shr 8": 16,
            "w = 0xEEE2 shr 4\nreturn byte(w)": 238,
            # The names of the library may have another use.
            "byte min = 4\nbyte peek = min\nreturn peek": 4,
            "poke(0x0FF0, a)\nw = 0x0FF0\nreturn peek(w) + peek(0x0FF0)": 144,
            "poke(4000, 1)\nlist[2] = 4000\nreturn peek(list[2])": 1,
            # A call ends an index, a first value, an argument or a line.
            "long[wide(2, 1)] = 5\nreturn long[wide(1, 2)]": 5,
            "word n = wide(b, 3) + steps[byte(wide(1, 2))]\nreturn n": 34,
            "wide(1, 2)\nword n = wide(wide(b, 2), 3)\nreturn n": 54,
            "clear_string(text)\nappend(text, a)\nappend(text, b)\n"
            "text[0] = text[1] + 1\nreturn text[0] * 10 + length(text)": 102,
        }

        self.check_results(head, start, cases)

    def test_small_words(self):
        """A word becomes a byte only if it never needs more, whatever gives it its value."""
        start = "byte b = 200\nword n = 0\nword m = 0\nword s = 0\n"
        head = "word big = 0\nword small = 0\ninteger i = 0\nword list[9]\n"
        head += "proc add(v: word)\nword twice = v * 2\nbig += twice\nend\n"
        # Its first variable has the cells of the parameter above.
        head += (
            "proc few(): word\nword k = 3\nfor j = 1 to k\nk = j\nend\nreturn k\nend\n"
        )
        high = "\nreturn byte(n / 256) * 10 + byte(n)"
        cases = {
            "n = 255\nm = n + 1\nreturn m / 256": 1,
            "n = b\nn = n + n" + high: 154,
            "n = b * 2 / 2" + high: 200,
            "n = 255\nn += 1" + high: 10,
            "n = 0\nn -= 1\nreturn n / 256": 255,
            # The value goes around through others.
            "for j = 1 to 9\nn = m\nm = s + 40\ns = n\nend" + high: 160,
            "for j = 1 to 20\nn = m\nm = s + 40\ns = n\nend" + high: 154,
            "for n = 250 to 255\ns += n\nend\nreturn s / 10": 151,
            "for n = 254 to 257\ns += n\nend\nreturn s / 10": 102,
            "for n = 3 downto 0\ns += n\nend\nreturn s + n": 6,
            "for n = b to b + 60\ns += 1\nend\nreturn s + byte(n)": 65,
            "m = 5\nfor n = m to m - 5\ns += 1\nend\nreturn s": 0,
            "n = 40\nm = n shl 3\nreturn m / 2": 160,
            "n = 1000 shr 2" + high: 250,
            "n = 1000 mod 256 or 15" + high: 239,
            "n = random(9)\nreturn n < 9": 1,
            "n = random(b * 4) + 250\nreturn n >= 250": 1,
            "i = -3\nreturn i + 5": 2,
            "i = 3\nn = i\nreturn n * 4": 12,
            "add(300)\nadd(4)\nreturn big / 4": 152,
            "return few() + few()": 6,
            "list[2] = 999\nn = list[2]" + high: 5,
            "small = 7\nadd(small)\nsmall = small xor 255\nreturn small + big": 6,
        }
        self.check_results(head, start, cases)
        # The second one needs both bytes everywhere.
        few, many = (
            selfhost.compile_and_run(
                f"{START}word n = {k}\nword m = n * 2\nreturn n + m\nend\n"
            )
            for k in (7, 700)
        )
        sizes = [selfhost.figures(x)["bytes"][0] for x in (few, many)]
        self.assertLess(sizes[0], sizes[1] - 10)

    def test_words_of_segments(self):
        """What one segment stores keeps a word in all of them."""
        text = "word n = 1\nproc double()\nn = n + n\nend\nsegment\nproc main()\n{}\nrestart"
        text += "\nend\nsegment\nproc main(): byte\nword m = n\nreturn m / 5\nend\n"
        for line, wanted in (("n = 200", 40), ("n = 200\ndouble()", 80), ("n = 9", 1)):
            made = selfhost.compile_and_run(text.format(line))
            self.assertEqual(
                (made["result"], on_host(text.format(line))), (wanted,) * 2
            )

    def test_first_fractions(self):
        """A first value of 0 needs no code, but only at the beginning of a program."""
        first = "fraction x = {0}\nfraction y = 2.5\nbyte n = 0\n"
        first += "".join(f"fraction more_{i} = {{0}}\n" for i in range(12))
        main = "proc main(): byte\nx += y\nreturn integer(x * 2)\nend\n"
        zero, one = (
            selfhost.compile_and_run(first.format(k) + main) for k in ("0", "0.0")
        )
        self.assertEqual((zero["result"], one["result"]), (5, 5))
        sizes = [selfhost.figures(x)["bytes"][0] for x in (zero, one)]
        self.assertLess(sizes[0], sizes[1] - 100)
        inner = "proc once()\nfraction z = 0\nz += 1.5\nn += integer(z * 2)\nend\n"
        text = f"{first.format(0)}{inner}proc main(): byte\nonce()\nonce()\nreturn n\nend\n"
        self.assertEqual(selfhost.compile_and_run(text)["result"], 6)
        # The segment takes the place of a fraction that the one before used.
        text = "byte n = 0\nsegment\nfraction a = 1.5\nproc main()\nn = integer(a * 2)\nrestart\n"
        text += "end\nsegment\nfraction c = 0\nproc main(): byte\nreturn integer(c) + n\nend\n"
        self.assertEqual(selfhost.compile_and_run(text)["result"], 3)

    def test_place_of_a_fraction(self):
        """An index is worked out before the value if one of them calls something."""
        head = "fraction x = 1.5\nfraction t[4]\nbyte log = 0\nbyte n = 2\n"
        head += "proc f(a: byte): byte\nlog = log * 3 + a\nreturn a\nend\n"
        end = "return integer((t[0] + t[1] * 2 + t[2] * 4 + t[3] * 8) * 2) + log * 7\nend\n"
        for row in (
            "t[f(1)] = f(2) * 1.5",
            "t[f(1)] += f(2) * 1.5",
            "t[f(3)] = x\nt[f(2)] -= x * f(1)",
            "t[n] = x * 2",
            "t[n + 1] = t[n] - x",
            "t[1] = 2\nt[t[1]] = x\nt[n - 1] /= t[f(1)] + x",
        ):
            with self.subTest(row):
                text = f"{head}{START}{row}\n{end}"
                made = selfhost.compile_and_run(text)
                self.assertEqual(made["result"], on_host(text))

    def test_random_fractions(self):
        """Programs with fractions show the same as in FAST Interactive."""

        def check(seed):
            text = Formulas(seed).text()
            try:
                wanted = screen(typed(text)[1])
            except ValueError:  # an endless loop
                return False
            if "?8 " in wanted:  # nested too deeply to type
                return False
            card = built_on_iskra(listed(text))
            if "?" in wanted:
                # It stops there without a word.
                with self.assertRaises(ValueError, msg=text):
                    launch(card, bytes(4096), b"")
                return False
            self.assertEqual(screen(launch(card, bytes(4096), b"")[2]), wanted, text)
            return True

        selfhost.generation(1)
        with ThreadPoolExecutor(6) as pool:
            done = list(pool.map(check, range(40)))
        self.assertGreater(sum(done), 20)

    def test_operators(self):
        """Random values with numbers known in advance and with variables, against Python"""
        known = [*range(13), 15, 16, 17, 20, 25, 31, 33, 48, 64, 96, 100, 127, 128, 129]
        known += [192, 255, 256, 257, 512, 768, 1000, 4096, 32768, 40000, 65535]

        def check(seed):
            r = random.Random(seed)
            values = {
                name: r.choice(known + [r.randrange(65536)] * 40) for name in "pqr"
            }
            values |= {name: r.randrange(256) for name in "xyz"}
            lines = [
                f"{'word' if v in 'pqr' else 'byte'} {v} = {values[v]}" for v in values
            ]
            lines += ["word o", START.strip()]
            for n in range(1, 25):
                op, left = r.choice([*OPERATORS]), r.choice([*values])
                a, right = values[left], r.choice([*values])
                if op in ("shl", "shr"):
                    b = r.randrange(18)
                elif r.random() < 0.6:
                    b = r.choice(known)
                else:
                    b = values[right]
                if op in ("/", "mod"):
                    b = b or 3
                if b != values[right] or r.random() < 0.5:
                    right = str(b)
                more = r.randrange(300)
                form = r.randrange(4)
                if form == 1:
                    left, a = f"({left} + {more})", (a + more) & 65535
                elif form == 2:
                    left, a = f"(({left} * 3) and 255)", a * 3 & 255
                result = OPERATORS[op](a, b) & 65535
                text = f"{left} {op} {right}"
                if form == 3:
                    other = r.choice([*values])
                    result = values[other] - result & 65535
                    text = f"{other} - ({text})"
                place = r.choice("opqrxyz")
                if place in "xyz":
                    result &= 255
                if place != "o":
                    values[place] = result
                lines += [
                    f"{place} = {text}",
                    f"if {place} != {result}",
                    f"return {n}",
                    "end",
                ]
            text = "\n".join([*lines, "return 0", "end", ""])
            return text, selfhost.compile_and_run(text)["result"]

        selfhost.generation(1)
        with ThreadPoolExecutor(6) as pool:
            for text, result in pool.map(check, range(120)):
                self.assertEqual(result, 0, text)

    def check_results(self, head, start, cases):
        """What each body returns, from both compilers"""

        def check(item):
            body, wanted = item
            text = f"{head}{START}{start}{body}\nend\n"
            return body, wanted, selfhost.compile_and_run(text)["result"], on_host(text)

        selfhost.generation(1)
        with ThreadPoolExecutor(6) as pool:
            for body, *results in pool.map(check, cases.items()):
                with self.subTest(body):
                    self.assertEqual(results, results[:1] * 3)

    def test_wide(self):
        """What programs do with LONG, FIXED and DECIMAL"""
        start = "long x = 70000\nlong y = -3\nfixed f = 1.5\nfixed g = -2.25\n"
        start += "decimal d = 1234567890123456\ndecimal c = 7\n"
        start += "byte b = 200\nword w = 50000\ninteger i = -300\n"
        head = "decimal rows[10]\nlong total = 5\n"
        head += "proc add(p: long, q: long): long\nreturn p + q\nend\n"
        head += "proc half(p: fixed): fixed\nreturn p / 2.0\nend\n"
        head += "proc sum(p: decimal, n: integer): decimal\nreturn p + 1\nend\n"
        head += "proc last(n: byte, p: decimal): byte\nreturn digit(p, n)\nend\n"
        cases = {
            # A LONG has 32 bits and a sign.
            "x = x * y\nreturn byte(x / -1000)": 210,
            "x = x + b * w / 1000\nreturn byte(x - 69990)": 10010 & 255,
            "return byte(x shr 10)": 68,
            "x = y shl 20\nreturn byte(x shr 19) + 10": 4,
            "return byte(x) + byte(x shr 16)": 113,
            "x = i\nreturn byte(x / 100) + 10": 7,
            "return byte(isqrt(x) + abs(y))": 264 + 3 - 256,
            "return byte(add(x, add(y, 3)) / 1000)": 70,
            "total += x\ntotal -= add(total, -5)\nreturn byte(total)": 5,
            "return byte(max(y, 5) - min(y, -9))": 14,
            "if x > w and y < 0\nreturn 1\nend\nreturn 2": 1,
            "x = 2147483647\nx += 1\nreturn x < 0": 1,
            "return byte(x mod 1000 + -y)": 3,
            # A FIXED counts in units of 1/65536.
            "return integer(f * 4.0) + integer(-g * 2.0)": 10,
            "return integer(f / 0.25) + integer(g)": 4,
            "return integer(half(f + half(g)) * 7.0)": 1,
            "f = -(f / g) * 3.0\nreturn integer(f * 4.0)": 7,
            "f = -0.5 - g\nreturn integer(f * 4.0)": 7,
            "f = f * 200.0 * g * 48.5\nreturn integer(f / -1000.0)": 32,
            "f = 32767.5\nf += 1\nreturn f < -32767.0": 1,
            "f = -0.0000152587890625\nreturn integer(f) == 0 and f < 0": 1,
            "return integer((g mod 1.0) * -8.0) + integer(f mod g)": 3,
            "x = long(i) * long(i) / 4096\nreturn byte(x)": 21,
            "return f > g and abs(g) == 2.25": 1,
            "return byte(long(fixed(b - 196))) + integer(f)": 5,
            # A DECIMAL has 16 digits.
            "return digit(d, 0) * 10 + digit(d, b - 185)": 61,
            "d = d * 9 + 9\nreturn digit(d, 0) + digit(d, 15) * 10": 13,
            "d = 9999999999999999\nd += 1\nreturn d == 0": 1,
            "c = c - 8\nreturn digit(c, 15)": 9,
            "return add_carry(d, d) + sub_borrow(c, d) * 2": 2,
            "return byte(d mod 100) + byte(d / 100000000000000)": 56 + 12,
            "return last(0, decimal(b shl 7)) + last(3, max(c, 3456))": 3,
            "rows[c == 7] = d\nrows[3] = rows[1] / 10\nrows[3] += 7\n"
            "return digit(rows[3], 0)": 2,
            # A text stands before a condition.
            'print "AB"\nif x > w\nreturn 1\nend\nreturn 2': 1,
            'print w, "AB", b\nx += 1\nreturn x > w': 1,
            # What waits in RAM belongs to the call, whatever stands around it.
            "b -= byte(sum(sum(c, 2), 3))\nreturn b": 191,
            "return byte(max(sum(decimal(b), 1), 9)) + last(b - 200, d)": 207,
            "return byte(add(byte(c), long(byte(d mod 100)) * 2))": 119,
        }
        self.check_results(head, start, cases)

    def test_imports(self):
        """Programs in several files, for two generations and the Python compiler"""

        def check(item):
            seed, program, result = item
            text, files, more = in_files(random.Random(seed), program)
            tape = in_order("a.fast", {**files, "a.fast": text}).values()
            for by in (1, 2):
                try:
                    made = selfhost.compile_and_run(list(tape), seed, by=by)
                except selfhost.Error as error:
                    self.assertIn(error.code, (2, 4, 13), text)
                    return False
                self.assertEqual(made["result"], result + more & 255, text)
            if seed % 4 == 0:
                try:
                    self.assertEqual(on_host(text, files), result + more & 255, text)
                except ValueError as error:
                    self.assertRegex(str(error), "exceeds 16 KiB|zero exhausted")
            return True

        selfhost.generation(2)
        with ThreadPoolExecutor(6) as pool:
            done = list(pool.map(check, programs(range(700, 780))))
        self.assertGreater(sum(done), 65)

    def test_import_cassettes(self):
        """Several files with each way to change cassettes, and with little RAM"""
        text = 'import "lib/twice.fast"\nbyte last = 9\n'
        text += START + "last += count_twice()\nreturn last\nend\n"
        files = {"lib/counter.fast": COUNTER, "lib/twice.fast": TWICE, "a.fast": text}
        tape = list(in_order("a.fast", files).values())
        self.assertEqual(selfhost.compile_and_run(tape, kib=8)["result"], 64)
        self.assertEqual(selfhost.compile_and_go(tape)[0], 64)
        source = selfhost.source_zones(tape)
        for answer in (selfhost.YES, selfhost.NO):
            last = selfhost.two_cassettes(source, answer)[0][-1]
            self.assertEqual((last.why, last.pc), ("stop", selfhost.STOP))

    def test_origin(self):
        """The place of a line that the Iskra shows"""
        files = {"b.fast": "const n = 1\n", "a.fast": 'import "b.fast"\nproc main()\n'}
        files = in_order("a.fast", files)
        found = [selfhost.origin(files, line) for line in (2, 3, 4)]
        self.assertEqual(found, ["b.fast:1", "a.fast:1", "a.fast:2"])

    def test_import_errors(self):
        """What the tape or the program lacks"""
        main = START + "return 1\nend\n"
        library = 'export "lib.fast"\nexport proc f()\nend\n'
        cases = {
            (library, 'import "b.fast"\n' + main): (7, 4),
            (library, "import lib\n" + main): (1, 4),
            (library, 'import "lib\n' + main): (1, 4),
            (library, 'proc g()\nend\nimport "lib.fast"\n' + main): (6, 6),
            (library, "byte f = 1\n" + main): (12, 4),
            (library, "export byte x\n" + main): (1, 4),
            (library, library, main): (12, 5),
            ('export "lib.fast"\nproc f()\nend\n', main): (1, 2),
            ('export "lib.fast"\nexport ' + main, main): (6, 5),
        }
        for tape, (code, line) in cases.items():
            with self.subTest(tape), self.assertRaises(selfhost.Error) as caught:
                selfhost.compile_and_run(tape)
            self.assertEqual(
                (caught.exception.code, caught.exception.line), (code, line)
            )
        # Upper case, as typed on the Iskra, means the same.
        text = ('EXPORT "LIB"\nEXPORT PROC F(): BYTE\nRETURN 7\nEND\n',)
        text += ('IMPORT "A/LIB.FAST"\nPROC MAIN(): BYTE\nRETURN F()\nEND\n',)
        self.assertEqual(selfhost.compile_and_run(text)["result"], 7)
        for files in (
            {
                "a.fast": 'import "x/t.fast"\nimport "y/t.fast"\n',
                "x/t.fast": "",
                "y/t.fast": "",
            },
            {
                "a.fast": 'import "a_file_with_a_long_name.fast"\n',
                "a_file_with_a_long_name.fast": "",
            },
        ):
            with self.assertRaisesRegex(ValueError, "short name"):
                in_order("a.fast", files)

    def test_assembly(self):
        """Assembly does the same with both compilers, and only simple lines pass."""
        chance = random.Random(5)
        lines = ["byte sum = 0"]
        for _ in range(60):
            # BF is behind all variables.
            lines += [assembly(chance, "BF"), "sum = sum * 3 + peek(0x2F)"]
        lines += [f"asm ADD B{n:X} | ST BF" for n in range(16)]
        lines += ["for i = 1 to 3", "if i == 2", "asm ADDI 7 | ST BF", "end", "end"]
        text = START + "\n".join([*lines, "return sum + peek(0x2F)", "end"]) + "\n"
        want = on_host(text)
        for by in (1, 2):
            self.assertEqual(selfhost.compile_and_run(text, by=by)["result"], want)
        # Fractions and LONG go through other segments.
        for first in ("fraction x = 1.5", "long x = 70000"):
            body = "x = x * 2\nasm ADDI 9 | ST BF\nasm ADD BF | ADDI 1 | ST BE\n"
            body += "byte n = peek(0x2E)\nif x > 2\nreturn n\nend\nreturn 0\nend\n"
            text = START + f"{first}\n{body}"
            self.assertEqual(selfhost.compile_and_run(text)["result"], 10, first)

    def test_random_wide(self):
        """Programs with LONG, FIXED and DECIMAL do the same with the Python compiler."""

        def check(seed):
            text = Wide(seed).text
            try:
                wanted = on_host(text)
            except ValueError as error:
                # Its code or its variables may be too many, and some overflow.
                self.assertRegex(
                    str(error), "exceeds 16|zero exh|jumps to itself", text
                )
                return False
            try:
                made = selfhost.compile_and_run(text, seed)
            except selfhost.Error as error:
                self.assertEqual(error.code, 2, text)
                return False
            self.assertEqual(made["result"], wanted, text)
            return True

        selfhost.generation(1)
        with ThreadPoolExecutor(6) as pool:
            done = list(pool.map(check, range(150)))
        self.assertGreater(sum(done), 90)

    def test_wide_examples(self):
        """The examples with these types, which MAIN calls here with some numbers"""
        folder = selfhost.HERE / "projects"
        grid = "byte s = 0\nfor i = 0 to 255\ns = s * 3 + top[i] + bottom[i] * 5\nend\n"
        ends = {
            "signed": "return byte(run(-32768, 32767) shr 8)\n",
            "fixed": "return byte(integer(run(-1.25, 0.5) * 4.0))\n",
            "decimal": "return digit(run(9007199254740993, 7), 3)\n",
            "mandelbrot": f"run()\n{grid}return s\n",
        }
        for name, end in ends.items():
            with self.subTest(name):
                text = (folder / f"{name}.fast").read_text()
                text = text.replace("proc main(", "proc run(")
                text = f"{text}{START}{end}end\n"
                made = selfhost.compile_and_run(text)
                self.assertEqual(made["result"], on_host(text))

    def test_examples(self):
        """These have no arguments."""
        folder = selfhost.HERE / "projects"
        library = {"lib/format.fast": (folder / "lib/format.fast").read_text()}
        for name, result, files, shown in (
            ("assembly", 1464, {}, ""),
            ("records", 7, {}, ""),
            ("balls", 213, {}, ""),
            ("imports", 4, library, "1125899906842624"),
        ):
            with self.subTest(name):
                text = (folder / f"{name}.fast").read_text()
                self.assertEqual(on_host(text, files), result)
                tape = in_order("a.fast", {**files, "a.fast": text})
                made = selfhost.compile_and_run(list(tape.values()))
                self.assertEqual(made["result"], result & 255)
                self.assertIn(shown, made["stops"][-1].shown)

    def test_signs(self):
        """What programs do with BOOL, SBYTE, INTEGER and numbers below 0"""
        start = "byte b = 200\nword w = 50000\nsbyte s = -100\ninteger i = -300\n"
        start += "bool f = true\nbool g = false\n"
        head = "const five = -5\nconst far = -300\ninteger list[8]\nbyte arr[256]\n"
        head += "proc same(n: integer): integer\nreturn n\nend\n"
        head += "proc upper(n: word): byte\nreturn byte(n shr 8)\nend\n"
        head += "proc both(a: bool, b: bool): bool\nreturn a and b\nend\n"
        cases = {
            # An integer gives the whole expression a sign.
            "i = s + s\nreturn byte(i shr 8)": 255,
            "return (w + i) / 256": 195,
            "i = same(s + s)\nreturn byte(i shr 8)": 255,
            "i = s + 300\nreturn byte(i)": 200,
            "i = -s\nreturn byte(i)": 100,
            "s = -128\ns = s / -1\nreturn byte(s)": 128,
            # Division goes towards 0, and the rest has the sign of the first operand.
            "return byte(i / 7)": 214,
            "return byte(i mod 7)": 250,
            "return byte(s / -7)": 14,
            "return byte(s mod -7)": 254,
            "i = -7 / 2\nreturn byte(i)": 253,
            "return byte(i shr 2)": 181,
            "return byte(i shr 20)": 255,
            "return byte(s shl 1)": 56,
            "return byte(i * 3 shr 8)": 252,
            # Comparisons
            "return (s > i) + (s < 5) * 2 + (5 > s) * 4 + (s >= -100) * 8": 15,
            "return (i == far) + (i > 0) * 2 + (s != -100) * 4": 1,
            "if s\nreturn not s\nend\nreturn 9": 0,
            # Conversions
            "return byte(s) - b": 212,
            "w = word(s)\nreturn byte(w shr 8)": 255,
            "i = integer(b)\nreturn byte(i shr 8)": 0,
            "s = sbyte(i)\nreturn byte(s)": 212,
            "i = sbyte(b)\nreturn byte(i shr 8)": 255,
            "s = 200\nreturn s + 256": 200,
            "i = 40000\nreturn i / 256": 157,
            # The right side of an update is an expression of its own.
            "i -= w > 7\nreturn i": 211,
            "integer k\nw = 0\nfor k = -5 to s + 97\nw += k * k\nend\nreturn w": 50,
            "sbyte k\nw = 0\nfor k = 3 downto -3\nw += k * k\nend\nreturn w": 28,
            # Numbers below 0
            "w = five\nreturn byte(w shr 8)": 255,
            "w = w + -5\nreturn byte(w shr 8)": 195,
            "return byte(-254 shr 1)": 129,
            "return upper(-5) + upper(far)": 253,
            "return b shr -255": 0,
            "return - -b + five": 195,
            # BOOL
            "f = b > 100 and i < 0\nreturn f": 1,
            "return both(f, not g) + both(f, g) * 2": 1,
            "if true and f or g\nreturn 1\nend\nreturn 2": 1,
            "f = f xor true\nreturn 5 + f": 5,
            "arr[f] = 7\narr[byte(-1)] = 8\nreturn arr[1] + arr[255]": 15,
            # Elements
            "list[2] = i\nlist[2] -= s\nreturn byte(list[2])": 56,
        }
        self.check_results(head, start, cases)

    def test_wrong_index(self):
        """A program stops at an index that is outside, and at division by zero."""
        head = "byte big[512]\nstring text[4]\n" + START + "byte a = 0\nword w = 512\n"
        for body in (
            "return big[w]",
            "return text[a]",
            "big[w] = 1\nreturn 1",
            "return 1 / a",
        ):
            with self.subTest(body):
                with self.assertRaisesRegex(ValueError, "the program stopped"):
                    selfhost.compile_and_run(f"{head}{body}\nend\n")

    def test_record_arrays(self):
        """Arrays of records, and of LONG, FIXED and DECIMAL, in both compilers"""
        monsters = """record m[16](x: fixed, y: fixed, hits: byte, total: long, next: byte)
long far[10] = 0
decimal much[32]
byte count = 0
proc turn(): byte
count += 1
return count
end
proc main(): word
byte i = 15
m[i].x = -3.5
m[i].y = m[i].x * 2.0
m[i].hits = 7
m[i].hits += i
m[i].total = 100000
m[i].total -= m[i].hits
m[2].next = i
m[1].hits = 1
m[turn()].hits += turn()
much[31] = 12345678901
much[i] = much[31] * 2
far[3] += m[m[2].next].total
if m[i].y < m[i].x and much[i] > much[31]
return word(far[3] - 99000) + word(-m[i].y) + m[1].hits + count
end
return 0
end
"""
        small = """record a[255](x: byte)
record b[2](on: bool, z: sbyte, p: page, w: word, n: integer)
string s[4]
byte row[3]
proc change(k: byte): word
b[k].w += k
b[k].n -= 2
return b[k].w
end
proc main(): word
byte i = 1
word old = a[254].x
a[254].x = 25
a[0].x = 1
b[1].on = a[254].x > 3
b[0].on = not b[i].on
b[i].z = -5
b[i].z += 2
b[i].p = row
page q = b[1].p
q[2] = 9
b[i].w = 1000
b[i].n = -7
clear_string(s)
append(s, 1)
s[0] = a[254].x
if b[i].on and not b[0].on and b[i].z < 0 and b[i].n < -6
return change(i) + change(1) + row[2] + s[0] + word(-b[1].n)
end
return 0
end
"""
        for text, wanted in ((monsters, 990), (small, 2048)):
            with self.subTest(text[:12]):
                self.assertEqual(on_host(text), wanted)
                made = selfhost.compile_and_run(text)
                self.assertEqual(made["result"], wanted & 255)
        head = "record m[16](x: fixed, hits: byte, on: bool, w: word)\nbyte a[8]\nlong l[4]\n"
        places = {
            "m[i].q = 1": 7,
            "m[i] = 1": 1,
            "i = m[i]": 1,
            "m = 1": 7,
            "a[i].x = 1": 1,
            "m[16].hits = 1": 7,
            "i = m[16].hits": 7,
            "m[300].w = 1": 7,
            "m[-1].w = 1": 7,
            "m[16].x = 1.0": 7,
            "fixed f = m[16].x": 7,
            "l[4] = 1": 7,
            "long n = l[4]": 7,
            "m[i].on = 1": 23,
            "m[i].x = i": 23,
            "i = m[i].x": 23,
            "m[i].on += 1": 23,
            "m[i:2].hits = 1": 1,
            "i = length(m)": 7,
        }
        cases = [
            (f"{head}{START}byte i = 3\n{body}\nreturn 1\nend\n", code, 6)
            for body, code in places.items()
        ]
        rows = {
            "record m[1](x: byte)": 3,
            "record m[256](x: byte)": 3,
            "record m[64](x: fixed, y: byte)": 3,
            "record m[4]()": 1,
            "record m[4](x: string)": 1,
            "record m[4](x: byte, x: byte)": 12,
            "record m[4](x: byte) = 0": 1,
            "long l[4] = 1": 3,
            "long l[65]": 3,
            "fixed f[65]": 3,
            "decimal d[33]": 3,
        }
        cases += [(f"{x}\n{START}return 1\nend\n", n, 1) for x, n in rows.items()]

        def check(case):
            text, *wanted = case
            with self.assertRaises(ValueError, msg=text):
                on_host(text)
            with self.assertRaises(selfhost.Error, msg=text) as caught:
                selfhost.compile_and_run(text, execute=False)
            error = caught.exception
            self.assertEqual([error.code, error.line], wanted, text)

        with ThreadPoolExecutor(6) as pool:
            list(pool.map(check, cases))

    def test_shared_counter(self):
        """A loop counts in a global variable, and a procedure can read it."""
        text = (
            "byte g = 9\nword total = 0\nproc add()\n    total += g\nend\n"
            "proc main(): byte\n    for g = 1 to 5\n        add()\n    end\n"
            "    return byte(total) * 10 + g\nend\n"
        )
        self.assertEqual(selfhost.compile_and_run(text)["result"], 155)
        self.assertEqual(on_host(text), 155)

    def test_segments_share_random_numbers(self):
        text = (
            "word first = 0\nsegment\nproc main()\nfirst = random(1000)\nrestart\nend\n"
            "segment\nproc main(): byte\nreturn byte(random(1000)) xor byte(first)\nend\n"
        )
        self.assertEqual(selfhost.compile_and_run(text)["result"], on_host(text))

    def test_part_of_a_table(self):
        """The procedure that reads it stands behind the last END, whatever lines follow."""
        table = 'table title = "ABC", 13, 10, "DEF"\n'
        show = "proc {}()\nput title[0 : 8]\n{}end\n"
        last = 'proc main()\nput "G"\nend\n'
        for lines in (0, 1, 3, 254, 300):
            gap = "// A\n" * lines
            cases = (
                ("byte x\nsegment\n" + table + show.format("main", "restart\n"), last),
                (table + show.format("show", ""), 'proc main()\nshow()\nput "G"\nend\n'),
            )
            for first, second in cases:
                text = f"{first}{gap}segment\n{second}"
                with self.subTest(lines=lines, text=first):
                    made = selfhost.compile_and_run(text)
                    self.assertEqual(made["stops"][-1].shown, "ABC\r\nDEFG")
                    wrong = text.replace('"G"', "1 +")
                    with self.assertRaises(selfhost.Error) as caught:
                        selfhost.compile_and_run(wrong)
                    line = wrong[: wrong.index("1 +")].count("\n") + 1
                    self.assertEqual(caught.exception.line, line)

    def test_parts_of_the_last_tables(self):
        """Each segment knows which of these procedures the common part has."""
        tables = "".join(f"table t{i} = {66 + i}, 65\n" for i in range(19))
        ask = 'if t18[0 : 2] == a[0 : 2]\nput "1"\nend\nif t16[0 : 2] != a[0 : 2]\nput "2"\nend\n'
        text = f"{tables}byte a[9]\nproc same()\na[0] = 84\na[1] = 65\n{ask}end\n"
        for end in ("restart\n", ""):
            text += f"segment\nproc main()\na[(a[(1 + 1) * 2] + 2) - 1] = 1\nsame()\n{ask}{end}end\n"
        self.assertEqual(selfhost.compile_and_run(text)["stops"][-1].shown, "12121212")

    def test_first_values_that_call(self):
        """What stands outside the procedures of the common part calls something, and that of the
        segment does not, while a procedure is called before it is known."""
        text = "fixed f = 1.5\nword n = 300\ntable t = 65, 66\nbyte a = n / 7\n"
        text += "segment\nproc main()\nput t[0 : 2]\nrestart\nend\n"
        text += "segment\nproc main(): byte\nput t[0 : 2]\nreturn a\nend\n"
        made = selfhost.compile_and_run(text)
        self.assertEqual(made["result"], 42)
        self.assertEqual(made["stops"][-1].shown, "ABAB")

    def test_condition_at_a_page(self):
        """A comparison that begins a page tests what it has loaded."""
        selfhost.generation(1)

        def check(n):
            body = "a += 1\nif no\nreturn 1\nend\n" * 90
            text = f"const no = 0\n{START}byte a = 0\na = a xor 64\n"
            text += "a += 0\n" * n + body + "return a\nend\n"
            return selfhost.compile_and_run(text)["result"], on_host(text)

        with ThreadPoolExecutor(6) as pool:
            for made, wanted in pool.map(check, range(6)):
                self.assertEqual(made, wanted)

    def test_flags(self):
        """AND, OR and XOR of two flags are right, and need nothing from the library."""
        head = "byte n = 0\nproc odd(k: byte): bool\nn += 1\nreturn (k and 1) != 0\nend\n"
        lines = (
            "c = a or b",
            "c = a and b",
            "c = a xor b",
            "c = (a or odd(j)) and not (a xor b)",
            "c = (a or b) == (b and odd(i))",
            "c = true and a or b and false",
            "if (a or b) != (a and b)\nc = true\nend",
        )
        body = "".join(
            f"c = false\n{line}\nsum = sum * 2 + byte(c)\n" for line in lines
        )
        text = (
            f"{head}{START}word sum = 0\nfor i = 0 to 1\nfor j = 0 to 1\n"
            "bool a = odd(i)\nbool b = odd(j)\nbool c\n"
            f"{body}end\nend\nreturn byte(sum xor (sum shr 8)) xor n\nend\n"
        )
        self.assertEqual(selfhost.compile_and_run(text)["result"], on_host(text))
        short = f"bool a = true\nbool b = false\n{START}%sreturn byte(a)\nend\n"

        def size(line):
            made = selfhost.compile_and_run(short % line, execute=False)
            return len(selfhost.unpack(made["tape"]).rstrip(b"\0"))

        for op in ("or", "and", "xor"):
            with self.subTest(op):
                self.assertLess(size(f"a = a {op} b\n"), size("") + 20)

    TABLES_AS_PARAMETERS = """table a = 5, 6, 7
byte n = 1
byte got[8]
integer s = -3
proc pick(t: table, i: byte): byte
return t[i]
end
segment
table b = 20, 30, 40
proc main()
got[0] = pick(a, n) + pick(b, n)
restart
end
segment
table c = 1, 2, 3
table d = "XYZ"
proc first(t: table): byte
if t[0] == 5 and (t[1] == 6 or t[2] == 0)
return t[n] shl 1
end
return t[t[0] and 1]
end
proc total(x: word, t: table, y: word, last: byte): word
if last == 1
t = d
end
for i = 0 to last
x += pick(t, i) * 2 + t[y shr 8]
end
return x
end
proc main(): byte
word sum = total(1000, a, 258, 2) + total(7000, c, 2, 1)
sum += first(a) + first(c) * s
return byte(sum) xor byte(sum / 256) xor got[0]
end
"""

    def test_tables_as_parameters(self):
        """A procedure reads the table that it gets, in each segment, and hands it on."""
        text = self.TABLES_AS_PARAMETERS
        self.assertEqual(selfhost.compile_and_run(text)["result"], on_host(text))
        head = "table a = 1, 2\ntable s: sbyte = 1, 2\nbyte b[4]\n%s"
        head += "proc pick(t: table): byte\n%s\nend\n"
        head += START + "return pick(%s)\nend\n"
        late = "proc early()\n%s\nend\n"
        for before, body, given, error in (
            ("", "return t[0]", "b", 7),
            ("", "return t[0]", "s", 7),
            ("", "return t[0]", "3", 7),
            ("", "return t", "a", 7),
            ("", "return -t", "a", 7),
            ("", "return t == 1", "a", 7),
            ("", "t = 1\nreturn 1", "a", 7),
            ("", "t[0] = 1\nreturn 1", "a", 7),
            ("", "key t\nreturn 1", "a", 7),
            ("", "put t[0 : 2]\nreturn 1", "a", 7),
            ("", "for t = 1 to 2\nend\nreturn 1", "a", 12),
            ("", "return table(1)", "a", 1),
            ("proc f(t: table, x: long)\nend\n", "return t[0]", "a", 23),
            (late % "pick(a)", "return t[0]", "a", 7),
            (late % "pick(1)", "return t[0]", "a", 7),
            ("record r(t: table)\n", "return t[0]", "a", 1),
            ("record r[2](t: table)\n", "return t[0]", "a", 1),
            ("proc f(): table\nreturn a\nend\n", "return t[0]", "a", 1),
        ):
            with self.subTest(before=before, body=body, given=given):
                with self.assertRaises(selfhost.Error) as caught:
                    selfhost.compile_and_run(head % (before, body, given))
                self.assertEqual(caught.exception.code, error)

    def test_deepest_calls(self):
        """Reading a table is a call as well. The processor remembers 16."""
        for value, most in ("1", 16), ("a[1]", 15), ("t[1]", 14):
            for more in 0, 1:
                text = f"table a = 5, 6\nproc p0(t: table): byte\nreturn {value}\nend\n"
                for i in range(1, most + more):
                    text += f"proc p{i}(t: table): byte\nreturn p{i - 1}(t) + 1\nend\n"
                text += f"{START}return p{most + more - 1}(a)\nend\n"
                with self.subTest(value=value, more=more):
                    if more:
                        with self.assertRaises(selfhost.Error) as caught:
                            selfhost.compile_and_run(text)
                        self.assertEqual(caught.exception.code, 21)
                    else:
                        want = most - 1 + (1 if value == "1" else 6)
                        got = selfhost.compile_and_run(text)["result"]
                        self.assertEqual(got, want)

    def test_hidden_variables(self):
        """The limit of a loop waits in two cells if it is no number. They count as
        well, and the counter takes two, since it can exceed a byte."""
        for n, more in (135, 0), (136, 1):
            text = "".join(f"byte v{i} = {i % 7}\n" for i in range(n))
            text += f"{START}byte sum = 0\n"
            text += "for i = 1 to v3 + 1\nsum += i\nend\n" * 5
            text += f"return sum + v{n - 1}\nend\n"
            with self.subTest(n):
                if not more:
                    got = selfhost.compile_and_run(text)["result"]
                    self.assertEqual(got, 50 + (n - 1) % 7)
                else:
                    with self.assertRaises(selfhost.Error) as caught:
                        selfhost.compile_and_run(text)
                    self.assertEqual(caught.exception.code, 13)

    def test_selected_page(self):
        """An array is selected once, and again after anything that selects another page."""
        head = "byte one[16] = 1\nbyte two[16] = 2\nbyte wide[512]\n"
        head += "proc touch(n: byte): byte\ntwo[n] += 5\nreturn two[n]\nend\n"
        start = "page p = one\nbyte i = 3\nword n = 300\n"
        cases = {
            "one[i] = 7\none[i + 1] = one[i] + 1\nreturn one[4]": 8,
            "p[i] = 9\np = two\nreturn p[i]": 2,
            "p = two\np[i] = 9\np = one\nreturn p[i] + two[i]": 10,
            "one[i] = touch(i)\nreturn one[i] + two[i]": 14,
            "one[i] = 4\ntouch(i)\none[i + 1] = 6\nreturn one[i] + one[i + 1]": 10,
            "wide[n] = 50\nwide[n - 256] = 7\nwide[n] += 1\nreturn wide[300] - wide[44]": 44,
            "one[i] = 4\nwide[n] = 9\none[i] += 1\nreturn one[i] + wide[n]": 14,
            "for k = 0 to 3\none[k] = k\np = two\nend\nreturn one[2] + p[1]": 4,
            "if i == 3\np = two\nend\np[i] += 1\nreturn p[i] + one[i]": 4,
            "if i == 4\ntwo[i] = 1\nend\none[i] += 1\nreturn one[i]": 2,
        }
        self.check_results(head, start, cases)

    def test_registers_of_segments(self):
        """A segment without fractions has registers for its procedures, and shares the cells of
        the common variables with one that needs them for the library."""
        text = "fixed f = 1.5\nbyte a = 3\nword w = 1000\n"
        text += "proc more(n: byte): word\nbyte m = n + a\nreturn w + m\nend\n"
        text += "segment\nproc main()\nf = f * 2.5\na += byte(integer(f))\nw = more(4)\nrestart\nend\n"
        text += "segment\nproc deep(x: byte): byte\nbyte y = x + 1\nw = more(y)\nreturn y + a\nend\n"
        text += "proc main()\nbyte k = 5\nfor i = 0 to 9\nk += deep(i)\nend\na = k\nrestart\nend\n"
        text += "segment\nproc main(): byte\nf = f + 0.25\nw += a + word(integer(f * 4.0))\nreturn byte(w) xor byte(w shr 8)\nend\n"
        made = selfhost.compile_and_run(text, kib=selfhost.LEAST)
        self.assertEqual(made["result"], on_host(text))

    def test_library(self):
        """The compiler that makes the tokens of the library makes the same ones with it in
        place, and a program gets only what it uses."""
        parts = selfhost.made()
        selfhost.built()
        selfhost.made.cache_clear()
        with patch.object(selfhost, "front", selfhost.built):
            self.assertEqual(selfhost.made(), parts)
        made = selfhost.compile_and_run(LIBRARY)["result"]
        self.assertEqual(made, on_host(LIBRARY))
        plain, product = (
            selfhost.compile_and_run(f"{START}byte a = 3\nreturn a {op} a\nend\n")
            for op in "+*"
        )
        sizes = [selfhost.figures(x)["bytes"][0] for x in (product, plain)]
        self.assertGreater(sizes[0], sizes[1] + 50)

    def test_display_stays_selected(self):
        """PUT sends at once, so the display is selected again after each statement that
        uses another device, and in each segment, which comes from the tape."""
        rows = ["c = 65", "poll n", "wait 2", "n = device(8, 15, 0)", "wait 1"]
        text = (
            "byte c\nsegment\nproc main()\nbyte n\n"
            + "".join(f"{row}\nput c\nc += 1\n" for row in rows)
            + "restart\nend\nsegment\nbyte row[2]\nproc main(): word\nput c\n"
            + 'save "A", row[0 : 2]\nput c + 1\nrewind\nput c + 2\nreturn 7\nend\n'
        )
        made = selfhost.compile_and_run(text)
        self.assertEqual(made["stops"][-1].shown, "ABCDEFGH")
        self.assertEqual(made["result"], 7)
        spec = dict(entry="a.fast", files={"a.fast": text}, target="unharvard", kib=8)
        with tempfile.TemporaryDirectory() as folder:
            tape = Path(folder, "tape")
            tape.write_bytes(bytes(build(spec)["debug"]["tape"]))
            runs = selfhost.machine("kib=8", f"insert={tape}", "power=1", "run")
        self.assertEqual(runs[-1].shown, "ABCDEFGH")

    def test_errors(self):
        """Wrong programs show the code and the line. The Python compiler refuses
        them too, unless it knows more of the language or has no such limit."""
        body = HEAD + START + "byte a = 1\n{}\nreturn a\nend\n"
        whole = START + "return 1\nend\n"
        refused = {
            "asm": 1,
            "asm ADDI": 1,
            "asm FOO 1": 1,
            "asm JMP 5": 1,
            "asm ADD A8": 1,
            "asm ADD C1": 1,
            "asm ST B12": 1,
            "asm IO 1": 1,
            "asm ADDI 5 5": 1,
            "asm ADDI 5 |": 1,
            "asm ADDI $": 1,
            "asm ADDI 256": 3,
            "asm ADDK 5": 3,
            "a = b": 7,
            "a = ": 1,
            "a == 1": 1,
            "a + = 1": 1,
            "a -=": 1,
            "a = 1 2": 1,
            "5 = a": 1,
            "b = a": 7,
            "byte a = 2": 12,
            "byte b -= 2": 1,
            "if a = 1": 1,
            "if a ! 1": 1,
            "if a <> 1": 1,
            "if a < = 1": 1,
            "else": 5,
            "until a": 5,
            "a = arr[1": 1,
            "a = q()": 7,
            "q(1)": 20,
            "f()": 20,
            "f(1, 2)": 20,
            "a = f(a": 1,
            "a = f(1) f(2)": 1,
            "a = 0x": 1,
            "a = 0b12": 1,
            "word w = 0x1_0000": 3,
            "word w = 0b1_0000_0000_0000_0000": 3,
            "a = min(1)": 20,
            "a = max(1, 2, 3)": 20,
            "record pair(x: byte)\na = pair": (7, 15),
            "record pair(x: byte)\na = pair.z": (7, 15),
            "record pair(x: byte)\npair = 1": (1, 15),
            "a = g.x": 1,
            "record pair(x: byte, x: byte)": 12,
            "record other(x)": 1,
            "record other(x: string)": 1,
            "record other()": 1,
            "record other(x: byte": 1,
            "a = isqrt()": 20,
            "peek = 1": 1,
            "a = poke(1, 2)": 7,
            "byte arr[4]\nbyte arr[5]": (12, 15),
            "const k = 1\nconst k = 2": (12, 15),
            "const k = 1000\nbyte k = 2": (12, 15),
            "tab[1] = 2": 7,
            "g = tab": 7,
            "a = g[1]": 1,
            "f = 1": 1,
            "a = h(1)": 7,
            "io(1, 2)": 20,
            "break": 6,
            "return": 19,
            "proc z()": 6,
            "restart 1": 1,
            "continue": 6,
            "until a == 1": 5,
            "for a = 1": 1,
            "for a = 1 to": 1,
            "a = (1 + 2": 1,
            "a = 1 + (2, 3)": 1,
            "a = 1 + q()": 7,
            "a = 1 + arr[2": 1,
            "a = poll(1)": 20,
            "arr[1 = 2": 1,
            "a xor= 1": 1,
            "word w = 65536": 3,
            "a = byte(a": 1,
            "a = byte a": 1,
            "word a = 1": 12,
            "a = arr[256]": 7,
            "a = arr[-1]": 7,
            "for i = -1 to 2": 7,
            "a = a / 0": 11,
            "a = a mod 0": 11,
            "a = a ** 2": 1,
            "a = a shl": 1,
            "a = shr 1": 1,
            "a = not": 1,
            "a = -": 1,
            "a = words_": 7,
            "words_[8] = 1": 7,
            "words_[1] = q()": 7,
            "a = text": 7,
            "a = text[4]": 7,
            "text[4] = 1": 7,
            "text = 1": 7,
            "append(text)": 1,
            "append(arr, 1)": 7,
            "a = length(arr)": 7,
            "a = append(text, 1)": 1,
            "clear_string(arr)": 7,
            "clear_string()": 1,
            "bool d = 1": 23,
            "bool d = a": 23,
            "bool d = true and a": 23,
            "bool d = true\nd += 1": (23, 15),
            "bool d[4]": 1,
            "sbyte d[4]": 1,
            "long l = 5000000000": 3,
            "fixed x = 32768.5": 3,
            "fixed x = a": 23,
            "decimal d = 12345678901234567": 3,
            "decimal d = a": 23,
            "decimal d = 5\nd = -d": (23, 15),
            "decimal d = 5\nd = d and 3": (23, 15),
            "decimal d = 5\nlong l = d": (23, 15),
            "fixed x = 1.5\nx = x or 1": (23, 15),
            "fixed x = 1.5\nlong l = x": (23, 15),
        }
        larger = {
            "byte while = 2": 22,
            "byte byte = 2": 22,
            "byte not = 2": 22,
            "\ta = 1": 1,
            "length(text)": 1,
        }
        cases = [
            (body.format(x), *(n if isinstance(n, tuple) else (n, 14)), both)
            for both, wrong in ((True, refused), (False, larger))
            for x, n in wrong.items()
        ]
        cases += [
            (START + "byte a = 1\nif a == 1\nuntil a == 1\n", 5, 4, True),
            (START + "repeat\nend\nreturn 1\nend\n", 5, 3, True),
            (START + "end\n", 19, 2, True),
            (START + "if 1 == 1\nreturn 1\nend\nend\n", 19, 5, True),
            (START + "return 1\n", 5, 3, True),
            (whole + "end\n", 6, 4, True),
            (whole + whole, 6, 4, True),
            ("proc f()\nreturn 1\nend\n" + whole, 6, 2, True),
            ("proc f()\nf()\nend\n" + whole, 10, 2, True),
            ("proc f(a: byte,)\nend\n" + whole, 1, 1, True),
            ("byte a[0]\n" + whole, 3, 1, True),
            ("byte a[7937]\n" + whole, 3, 1, True),
            ('table a = "AB\n' + whole, 1, 1, True),
            ("table a = 1, -1\n" + whole, 3, 1, True),
            ("table a: sbyte = 1,\n 128\n" + whole, 3, 2, True),
            ("table a: word = 1\n" + whole, 1, 1, True),
            ("table a = 1,\n\n2 3\n" + whole, 1, 3, True),
            (START + "byte a = min(1,\n\n2)\nreturn b\nend\n", 7, 5, True),
            ("proc f()\nbyte a[4]\nend\nproc main()\na[1] = 1\nend\n", 7, 5, True),
            ("\n", 6, 2, False),
            (START + 1000 * "\n" + "a = 1\n", 7, 1002, True),
            (START + 12340 * "\n" + "a = 1\n", 7, 12342, True),
            (START + 20000 * "\n" + "a = 1\n", 7, 20002, True),
            (START + f"byte {'a' * 16} = 1\nreturn 1\nend\n", 12, 2, False),
            (START + "byte a = 1\n" + 17 * "if a == 1\n", 8, 19, False),
            (
                START + "byte a = 1\n" + 256 * "if a == 1\nend\n" + "return 1\nend\n",
                4,
                513,
                False,
            ),
            ("byte arr[2]\nbyte arr = 1\n" + whole, 12, 2, True),
            ("const k = 300\nbyte k\n" + whole, 12, 2, True),
            ("byte random\n" + whole, 12, 1, False),
            (START + "print 1:\nend\n", 1, 2, True),
            (START + "f(1)\nend\nproc f(a, b)\nend\n", 6, 4, False),
            ("proc g()\nf(1)\nend\n" + whole, 7, 2, True),
            ("proc g()\nf(1)\nend\nproc f(a, b)\nend\n" + whole, 20, 4, True),
            ("proc g()\nf(1)\nf()\nend\nproc f(a)\nend\n" + whole, 20, 3, True),
            (START + f"byte a = 1\nreturn 1{127 * ' + a'}\nend\n", 8, 3, False),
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
        # Four numbers below those of the library stand for a small number and the operator
        # behind it: 0 and ==, 0 and !=, 1 and +, 1 and -.
        many = selfhost.SHARED - selfhost.VARIABLES - 3
        names = "".join(f"byte a{i} = {i}\n" for i in range(many))
        cases.append((names + whole, 13, many, False))
        # The processor remembers 16 calls, wherever the procedures stand.
        first, *rest = chain(17)
        for order in ([first, *rest], [*rest[::-1], first]):
            text = "word n = 0\n" + "".join(order)
            cases.append((f"{text}{START}p16(1)\nreturn n\nend\n", 21, 54, True))
        cases.append(("proc a()\nb()\nend\nproc b()\na()\nend\n" + whole, 21, 5, False))

        def refuse(case):
            found = []
            for compile_ in (selfhost.compile_and_run, on_host)[: 1 + case[3]]:
                try:
                    found.append(compile_(case[0]))
                except ValueError as error:
                    found.append(error)
            return case, found

        selfhost.generation(1)
        with ThreadPoolExecutor(6) as pool:
            for (text, code, line, _), found in pool.map(refuse, cases):
                with self.subTest(text):
                    self.assertIsInstance(found[0], selfhost.Error)
                    self.assertEqual((found[0].code, found[0].line), (code, line))
                    self.assertIsInstance(found[-1], ValueError)

    def test_limits(self):
        """As many variables and open blocks as there may be, and much code."""
        names = "".join(f"byte a{i} = {i}\n" for i in range(83))
        total = "".join(f"a0 += a{i}\n" for i in range(1, 83))
        deep = 16 * "if a1 == 1\n" + "a0 += 100\n" + 16 * "end\n"
        text = names + START + total + deep + "return a0\nend\n"
        made = selfhost.compile_and_run(text)
        self.assertEqual(made["result"], sum(range(83)) + 100 & 255)
        # The addresses of a procedure share a page. The second one here does not fit the
        # page of the first one, although that is not full.
        ifs = "if n == 1\nn += 1\nend\n"
        text = f"byte n = 0\nproc a()\n{180 * ifs}end\n{START}{100 * ifs}a()\n"
        made = selfhost.compile_and_run(text + "return n + 7\nend\n")
        self.assertEqual(made["result"], 7)
        # As many calls as the processor remembers
        text = "word n = 0\n" + "".join(chain(16)[::-1])
        made = selfhost.compile_and_run(f"{text}{START}p15(7)\nreturn n\nend\n")
        self.assertEqual((made["result"], made["stops"][-1].depth), (7, 16))
        # The library may keep something while a global variable gets its first value.
        text = "word a = 300\nword b = 7\nword x = a * b + b * 11 + a / b\n"
        made = selfhost.compile_and_run(f"{text}{START}return byte(x - 2000)\nend\n")
        self.assertEqual(made["result"], 300 * 7 + 77 + 42 - 2000)
        # The program reaches the upper half of the card, but no further.
        text = names + START + "{}return a80\nend\n"
        made = selfhost.compile_and_run(text.format(500 * "a80 -= a81\n"))
        self.assertGreater(len(made["tape"]), 4096 + 256)
        self.assertEqual(made["result"], (80 - 500 * 81) & 255)
        with self.assertRaisesRegex(selfhost.Error, "18 "):
            selfhost.compile_and_run(text.format(1000 * "a80 -= a81\n"), execute=False)
        with self.assertRaisesRegex(selfhost.Error, "4 "):
            selfhost.compile_and_run(
                START + "byte a = 1\n" + 5000 * "a = 1\n", execute=False, kib=16
            )

    def test_text_places(self):
        """Texts in expressions, one of which begins at each place of a page"""

        def check(more):
            # These take 4 and 5 bytes in the tokens.
            fours = next(n for n in range(5) if (more - 4 * n) % 5 == 0)
            fill = ["b = 1"] * fours + ["b = 9"] * ((more - 4 * fours) // 5)
            # The passes align the tokens to either end.
            lines = [*fill, *['n += a[0 : 1] == "B"'] * 20, *fill]
            head = "byte a[4]\nbyte b = 0\nbyte n = 0\n"
            text = "\n".join(
                [head + START + 'a[0] = "B"', *lines, "return n", "end", ""]
            )
            return selfhost.compile_and_run(text)["result"]

        selfhost.generation(1)
        with ThreadPoolExecutor(6) as pool:
            self.assertEqual(set(pool.map(check, range(16, 48))), {20})

    def test_long_names(self):
        """Names of 15 letters, which begin at each place of a page in one of the programs"""

        def check(more):
            first = [
                f"const {'a' * (more // 2 + 1)} = 1",
                f"const {'b' * (more - more // 2)} = 1",
            ]
            names = [f"name_number_{i:03}" for i in range(40)]
            text = "\n".join(
                [*first, *(f"byte {n} = {i}" for i, n in enumerate(names))]
            )
            total = " + ".join(names[::13])
            return selfhost.compile_and_run(f"{text}\n{START}return {total}\nend\n")[
                "result"
            ]

        selfhost.generation(1)
        with ThreadPoolExecutor(6) as pool:
            self.assertEqual(set(pool.map(check, range(1, 21))), {13 + 26 + 39})

    def test_memory(self):
        """A source that is too long for 8 KiB of data RAM compiles with 16 KiB."""
        text = START + "byte a = 1\n" + 700 * "a += 1\n" + "return a\nend\n"
        with self.assertRaisesRegex(selfhost.Error, "4 "):
            selfhost.compile_and_run(text, execute=False, kib=selfhost.LEAST)
        self.assertEqual(selfhost.compile_and_run(text)["result"], 701 & 255)

    def test_rounds(self):
        """With less RAM a long program takes more rounds and comes out the same."""
        text = selfhost.long_program(6, 100)
        alone = selfhost.source_zones(text)
        made = selfhost.compile_and_run(text)
        want = {n: made[n] for n in ("result", "tape")}
        before = len(selfhost.input_tape(text)), len(selfhost.generation(1))
        ask = ["SOURCE TAPE", "COMPILER TAPE"]

        def compiled(kib):
            found = selfhost.compile_and_run(text, kib=kib)
            return found["rounds"], {n: found[n] for n in want}

        def same_cassette(kib):
            result, tape = selfhost.compile_and_go(text, kib=kib)
            return dict(result=result, tape=tape[before[0] :])

        def apart(answer):
            stops, tape = selfhost.two_cassettes(alone, answer, kib=12)
            return [s.shown.strip() for s in stops], tape

        with ThreadPoolExecutor(6) as pool:
            found = pool.map(compiled, (64, 24, 12, 8))
            same = pool.map(same_cassette, (64, 12))
            new, old = pool.map(apart, (selfhost.YES, selfhost.NO))
            rounds, results = zip(*found)
            self.assertEqual((made["rounds"], *rounds), (1, 1, 1, 2, 6))
            self.assertEqual([*results, *same], 6 * [want])
        self.assertEqual((new[1], old[1][before[1] :]), 2 * (want["tape"],))
        # A round has room for the tables of 14 segments.
        text = selfhost.long_program(30, 3)
        made = selfhost.compile_and_run(text)
        self.assertEqual((made["rounds"], made["result"]), (3, on_host(text)))
        # A round may begin again before it records, and then asks for both once more.
        for shown, more, last in (
            (new[0], ["PROGRAM TAPE"], ["OK", ""]),
            (old[0], [], [""]),
        ):
            first = shown.index("NEW TAPE Y/N")
            self.assertEqual(shown[:first], first // 2 * ask)
            end = len(shown) - len(more + last)
            self.assertEqual(shown[end:], more + last)
            self.assertEqual(shown[end - 2 : end], ask)

    def test_stages(self):
        """The stages for the Verilog model reach from power-on to the result."""
        text = selfhost.long_program()
        with tempfile.TemporaryDirectory() as name:
            found = selfhost.stages(text, selfhost.LEAST, Path(name))
            files = {p.name for p in Path(name).glob("*.ram")}
        self.assertEqual(files, {f"{n}.ram" for n in range(len(found) + 1)})
        # The key comes in one of them, and others follow.
        keys = [n for n, actions, *_ in found if len(actions) > 1]
        self.assertEqual(len(keys), 1)
        self.assertLess(keys[0], len(found) - 1)

    def test_errors_in_rounds(self):
        """Every error shows before anything is recorded, with its line in the source."""
        text = selfhost.long_program(6, 100)
        lines = text.split("\n")
        # The last segment gets too long, or a procedure of it may not return a value.
        long = "\n".join(f"total = total * {n} + own" for n in range(2, 300))
        missing = "proc none(): byte\nif n == 1\nreturn 1\nend\nend\n"
        last = lines.index("byte own = 6")
        for at, wrong, code in (
            (lines.index("return byte(total + small)"), "return byte(total + smal)", 7),
            (len(lines) - 5, "add(1, 2)", 20),
            (lines.index("add(14)", 1200), "bool b = 5", 23),
        ):
            with self.subTest(wrong):
                changed = "\n".join([*lines[:at], wrong, *lines[at + 1 :]])
                for kib in (8, 16, 64):
                    with self.assertRaises(selfhost.Error) as found:
                        selfhost.compile_and_run(changed, kib=kib)
                    error = found.exception
                    self.assertEqual((error.code, error.line), (code, at + 1), kib)
                    self.assertEqual(error.recorded, 0)
        for more, code in ((missing, 19), (f"proc none()\n{long}\nend\n", 18)):
            changed = "\n".join([*lines[: last + 1], more, *lines[last + 1 :]])
            with self.subTest(code), self.assertRaises(selfhost.Error) as found:
                selfhost.compile_and_run(changed, kib=12)
            error = found.exception
            self.assertEqual((error.code, error.recorded), (code, 0))

    def test_late_features(self):
        """What only the last segment needs is known to the rounds before it."""
        text = selfhost.long_program(6)
        at = text.rindex("return byte(total + small)")
        for lines in (
            "fraction f = total / 7.0\ntotal = integer(f)\n",
            "long l = long(total) * 100000\ntotal = word(l / 65536)\n",
            "decimal d = decimal(total) / 3\ntotal = word(d)\n",
            "print total\n",
            "word most = 0\nfor i = 1 to total\nmost = i\nend\ntotal = most * 3\n",
        ):
            with self.subTest(lines):
                late = text[:at] + lines + text[at:]
                found = [selfhost.compile_and_run(late, kib=kib) for kib in (64, 11)]
                self.assertEqual([f["result"] for f in found], 2 * [on_host(late)])
                self.assertEqual([f["rounds"] > 1 for f in found], [False, True])
                self.assertEqual(found[0]["tape"], found[1]["tape"])

    def test_common_words(self):
        """A round that keeps few segments may not judge a word that others use too.

        The next segment has a word where this one has a small number.
        """
        text = selfhost.long_program()
        text = text.replace("small += 3\n", "small = small * 200\n")
        text = text.replace("byte(total + small)", "byte(total + small / 256)")
        first, last = (
            "word small_ = 3\nn += small_\n",
            "word large = total * 7\nn += large\n",
        )
        parts = text.split("total += own\n")
        text = (
            parts[0] + first + parts[1] + last + "total += own\n".join(["", *parts[2:]])
        )
        found = [selfhost.compile_and_run(text, kib=kib) for kib in (64, 8)]
        self.assertEqual([f["result"] for f in found], 2 * [on_host(text)])
        self.assertEqual(found[0]["tape"], found[1]["tape"])

    def shown(self, tape, *more):
        """What the Iskra shows with this cassette, or at last after more actions."""
        with tempfile.NamedTemporaryFile() as file:
            Path(file.name).write_bytes(tape)
            actions = f"kib={selfhost.LEAST}", f"insert={file.name}", "power=1", "run"
            return selfhost.machine(*actions, *more)[-1].shown

    def test_tape_faults(self):
        compiler = len(selfhost.generation(1))
        whole = selfhost.input_tape(START + 300 * "\n")
        # The tape ends inside the source, or a blank one is put in for it.
        self.assertEqual(self.shown(whole[: compiler + 256]), "?16 238")
        blank = "insert=", f"key={selfhost.YES}", "run"
        self.assertEqual(self.shown(whole[:compiler], *blank), "?16 1")


if __name__ == "__main__":
    unittest.main()
