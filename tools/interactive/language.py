"""Lower a scalar FAST subset to simple operations with static storage."""

from dataclasses import dataclass
from ..fast.syntax import parse

OPS = dict(
    zip(
        "+ - * / mod and or xor shl shr = <> < > <= >=".split(),
        "add sub mul div mod band bor bxor shl shr eq ne lt gt le ge".split(),
        strict=True,
    )
)
COMPARE = ("eq", "ne", "lt", "gt", "le", "ge")
BASE = 160
STACK = 224


@dataclass(frozen=True)
class Mark:
    n: int


class Program:
    def __init__(self, source):
        glob, self.procs = parse(source)
        self.source = source
        self.rows = []
        self.labels = {}
        self.line = 0
        self.slots = {}
        self.constants = {}
        self.arrays = {}
        self.types = {}
        self.scope = ""
        self.temp = 0
        self.marks = 0
        self.used = 0
        self.graph = {p: set() for p in self.procs}
        self.frames = {}
        if "main" not in self.procs:
            raise ValueError("missing main")
        for _, (_, name, t, n, v) in glob:
            if (
                t != "byte"
                or type(n) != int
                or not 1 <= n <= 256
                or v is not None
                or name in self.arrays
                or len(self.arrays) >= 14
            ):
                raise ValueError("expected global byte array")
            self.arrays[name] = (2 + len(self.arrays), n)
        for name, p in self.procs.items():
            args = [self.slot((name, k), t) for k, t in p.args]
            result = self.slot((name, "@result"), p.result or "byte")
            ret = self.slot((name, "@link")) if name != "main" else None
            self.frames[name] = (self.mark(), args, result, ret)
        self.result = self.frames["main"][2]
        for name in dict.fromkeys(["main", *self.procs]):
            self.scope = name
            p = self.procs[name]
            self.bind(self.frames[name][0])
            self.line = p.line
            self.block(p.body)
            if p.result and (not p.body or p.body[-1][1][0] != "return"):
                raise ValueError("expected final return")
            if not p.result:
                self.exit()
        for name in self.graph:
            self.check_calls(name, ())

    def check_calls(self, name, path):
        if name in path or len(path) >= 16:
            raise ValueError("recursive or excessive call depth")
        for sub in self.graph[name]:
            self.check_calls(sub, (*path, name))

    def slot(self, key, t="byte"):
        if t not in ("bool", "byte", "word", "decimal"):
            raise ValueError(f"unsupported type {t}")
        if key in self.slots:
            raise ValueError(f"duplicate {key}")
        x = BASE + self.used
        self.used += 8 if t == "decimal" else 2
        if BASE + self.used > STACK:
            raise ValueError("scalar storage exhausted")
        self.slots[key] = x
        self.types[x] = t
        return x

    def scratch(self, t):
        self.temp += 1
        key = (self.scope, self.temp, t)
        return self.slots.get(key) or self.slot(key, t)

    def const(self, n):
        if not 0 <= n <= 65535:
            raise ValueError("constant out of range")
        if n not in self.constants:
            self.constants[n] = self.slot(("#", n), "word" if n > 255 else "byte")
        return self.constants[n]

    def temporary(self, x):
        return any(
            isinstance(k[1], int) and len(k) == 3 and v == x
            for k, v in self.slots.items()
        )

    def mark(self):
        self.marks += 1
        return Mark(self.marks)

    def bind(self, m):
        self.labels[m] = len(self.rows)

    def emit(self, op, *args):
        self.rows.append((self.line, op, args))

    def lookup(self, name):
        if (self.scope, name) not in self.slots:
            raise ValueError("unknown variable " + name)
        return self.slots[self.scope, name]

    def move(self, d, x):
        if d == x:
            return
        if "decimal" in (self.types[d], self.types[x]):
            raise ValueError("decimal needs binary add or subtract")
        if self.types[d] == "word":
            self.emit("movw", d, x)
        elif self.types[x] == "word":
            raise ValueError("narrowing assignment")
        else:
            self.emit("mov", d, x)

    def index(self, e):
        _, name, i = e
        if name not in self.arrays:
            raise ValueError("unknown array")
        page, n = self.arrays[name]
        if isinstance(i, int) and i >= n:
            raise ValueError("array bound")
        x = self.value(i)
        if self.types[x] not in ("byte", "bool"):
            raise ValueError("byte index required")
        return page, x

    def value(self, e, d=None):
        if isinstance(e, int):
            x = self.const(e)
        elif isinstance(e, str):
            x = self.lookup(e)
        elif e[0] == "index":
            page, i = self.index(e)
            x = d if d and self.types[d] in ("bool", "byte") else self.scratch("byte")
            self.emit("read", x, page, i)
        elif e[0] == "call":
            _, name, *args = e
            if name in ("norm", "qmul", "slt") and len(args) == 2:
                a, b = map(self.value, args)
                if "decimal" in (self.types[a], self.types[b]):
                    raise ValueError("binary operands required")
                x = self.scratch("word")
                self.emit(name, x, a, b)
            elif name == "read_key" and not args:
                x = self.scratch("byte")
                self.emit("input", x)
            elif name == "put" and len(args) == 1:
                x = self.value(args[0])
                self.emit("output", x)
            else:
                if name == "main" or name not in self.frames:
                    raise ValueError("invalid call")
                self.graph[self.scope].add(name)
                entry, params, out, ret = self.frames[name]
                if len(params) != len(args):
                    raise ValueError("argument count")
                actual = [self.value(arg) for arg in args]
                for param, a in zip(params, actual):
                    self.move(param, a)
                self.emit("call", ret, entry)
                x = self.scratch(self.types[out])
                self.move(x, out)
        else:
            if e[0] == "neg":
                e = ("-", 0, e[1])
            if e[0] == "not":
                a = self.value(e[1])
                b = self.const({"word": 65535, "bool": 1}.get(self.types[a], 255))
                op = "bxor"
            else:
                op = OPS.get(e[0])
                if not op:
                    raise ValueError("unsupported expression")
                a = self.value(e[1])
                b = self.value(e[2])
            if "decimal" in (self.types[a], self.types[b]):
                if (
                    op not in ("add", "sub")
                    or not d
                    or any(self.types[v] != "decimal" for v in (a, b, d))
                ):
                    raise ValueError("expected decimal operands and result")
                self.emit("bcd" + op, d, a, b)
                return d
            wide = "word" in (self.types[a], self.types[b]) or (
                d and self.types[d] == "word" and op not in COMPARE
            )
            t = "bool" if op in COMPARE else "word" if wide else "byte"
            if d and (
                self.types[d] == "decimal" or t == "word" and self.types[d] != "word"
            ):
                raise ValueError("narrowing expression")
            x = (
                d
                if d and (self.types[d] == "word") == (t == "word")
                else self.scratch(t)
            )
            self.emit(op + ("w" if wide else ""), x, a, b)
        if d:
            self.move(d, x)
        return x

    def condition(self, e):
        x = self.value(e)
        if self.types[x] == "word":
            result = self.scratch("bool")
            self.emit("new", result, x, self.const(0))
            return result
        if self.types[x] == "decimal":
            raise ValueError("decimal condition")
        return x

    def exit(self):
        if self.scope == "main":
            self.emit("halt")
        else:
            self.emit("ret", self.frames[self.scope][3])

    def block(self, body):
        for line, (kind, *s) in body:
            self.line = line
            self.temp = 0
            if kind == "decl":
                name, t, n, e = s
                if n is not None:
                    raise ValueError("local array")
                d = self.slot((self.scope, name), t)
                if e is not None:
                    self.value(e, d)
            elif kind == "set":
                lhs, e = s
                if isinstance(lhs, str):
                    self.value(e, self.lookup(lhs))
                else:
                    page, i = self.index(lhs)
                    x = self.value(e)
                    if self.types[x] not in ("byte", "bool"):
                        raise ValueError("byte array value")
                    self.emit("write", page, i, x)
            elif kind == "return":
                if (s[0] is None) != (self.procs[self.scope].result is None):
                    raise ValueError("return type")
                if s[0] is not None:
                    self.value(s[0], self.frames[self.scope][2])
                self.exit()
            elif kind == "do":
                self.value(s[0])
            elif kind == "for":
                name, first, direction, last, loop = s
                i = self.slots.get((self.scope, name)) or self.slot((self.scope, name))
                if self.types[i] != "byte":
                    raise ValueError("byte loop required")
                limit = self.slot((self.scope, self.mark()))
                self.value(last, limit)
                self.value(first, i)
                begin, after = self.mark(), self.mark()
                down = direction == "downto"
                self.emit("ltj" if down else "gtj", i, limit, after)
                self.bind(begin)
                self.block(loop)
                self.line = line
                self.emit("eqj", i, limit, after)
                self.emit("sub" if down else "add", i, i, self.const(1))
                self.emit("jump", begin)
                self.bind(after)
            elif kind in ("if", "while", "repeat"):
                test, loop, other = s
                begin, alt, after = self.mark(), self.mark(), self.mark()
                self.bind(begin)
                if kind == "repeat":
                    self.block(loop)
                    self.line = line
                    self.temp = 0
                    self.emit("zero", self.condition(test), begin)
                    continue
                self.emit("zero", self.condition(test), alt)
                self.block(loop)
                if kind == "while":
                    self.emit("jump", begin)
                if other:
                    self.emit("jump", after)
                self.bind(alt)
                self.block(other)
                self.bind(after)
            else:
                raise ValueError("unsupported statement " + kind)

    def memory(self, args=(), arrays=None):
        ram = bytearray(4096)
        for x, v in [
            *zip(self.frames["main"][1], args, strict=True),
            *((v, k) for k, v in self.constants.items()),
        ]:
            if self.types[x] == "decimal":
                if not 0 <= v < 10**16:
                    raise ValueError("invalid decimal")
                ram[256 + x : 264 + x] = bytes.fromhex(f"{v:016d}")[::-1]
                continue
            ram[256 + x : 258 + x] = v.to_bytes(
                2 if self.types[x] == "word" else 1, "little"
            ).ljust(2, b"\0")
        for name, data in (arrays or {}).items():
            page, n = self.arrays[name]
            if len(data) > n:
                raise ValueError("array overflow")
            ram[page * 256 : page * 256 + len(data)] = data
        return ram
