"""Static declarations, name lookup and procedure analysis."""

from collections import Counter
from dataclasses import replace
import re
from .numeric import SIGNED, Constant
from .loops import tail_loop
from .syntax import NAME, TYPES, walk
from .backend import PAIRS, width


def widened(node):
    """Whether this is a product such as long(x) * long(y)."""
    return (
        len(node) == 3
        and node[0] == "*"
        and all(isinstance(x, tuple) and x[:2] == ("call", "long") for x in node[1:])
    )

# How many of the 22 registers the global variables may take.
GLOBAL_REGISTERS = 8


def leaves(body):
    """Does a break in this body end the loop around it?"""
    return any(
        s[0] == "break" or s[0] == "if" and (leaves(s[2]) or leaves(s[3]))
        for _, s in body
    )


def returns(body):
    """A list of statements that never reaches its end needs no return there."""
    return any(
        s[0] in ("return", "restart")
        or s[0] == "if"
        and returns(s[2])
        and returns(s[3])
        or s[0] == "while"
        and s[1] == "true"
        and not leaves(s[2])
        for _, s in body
    )


class Semantics:
    def learn(self):
        """Tell the meaning what the names stand for."""
        for name, (kind, cells) in self.env.items():
            if name not in self.meaning.names:
                self.meaning.known(name, kind, cells)

    def settled(self, s):
        """A global declaration with its first value settled."""
        if s[4] is None:
            return s
        e = s[4]
        if s[2] != "const":
            return *s[:4], self.meaning.into(e, s[2])
        return *s[:4], self.meaning.kept(e)

    def declare(self, s, pointer=False):
        _, name, t, n, val = s
        # A local name can hide one from outside the procedure.
        own = {k for k, v in self.env.items() if v is not self.outer.get(k)}
        if not re.fullmatch(NAME, name) or name in own:
            raise ValueError("invalid or duplicate name " + name)
        if other := next((k for k in own if k.lower() == name.lower()), None):
            raise ValueError(f"{name} differs from {other} only by case")
        if t == "const":
            if (
                n is not None
                or val is None
                or any(x and x[0] in ("index", "call") for x in walk(val))
            ):
                raise ValueError("expected constant")
            typ, v = self.value(val)
            if not all(isinstance(x, int) for x in v):
                raise ValueError("constant required")
            number = self.constant(val)
            if number is None and typ in ("byte", "word"):
                number = sum(x << 8 * i for i, x in enumerate(v))
            self.env[name] = typ, Constant(v, number)
        elif isinstance(n, tuple) or t == "string":
            if val is not None:
                raise ValueError("unexpected initializer")
            self.aggregate(name, t, n)
            if t == "string":
                self.string_op("clear_string", [name])
        elif n is not None:
            if t == "decimal" and 1 <= n <= 32 and val is None:
                if self.array >= 4 * self.kib:
                    raise ValueError("RAM exhausted")
                self.env[name] = "decimal_array", (self.array, n)
                self.array += 1
                return
            if t in PAIRS.values() and 1 <= n <= 128:
                if self.array >= 4 * self.kib:
                    raise ValueError("RAM exhausted")
                self.env[name] = t + "_array", (self.array, n)
                self.array += 1
                return
            if t in PAIRS.values():
                raise ValueError(f"expected {t} array of 1..128 elements")
            pages = 1 if 1 <= n <= 256 else n // 256 if n % 256 == 0 else 0
            if t != "byte" or pages < 1:
                raise ValueError("expected byte array of 1..256 elements or whole pages")
            if self.array + pages > 4 * self.kib:
                raise ValueError("RAM exhausted")
            self.env[name] = "array", (self.array, n)
            self.array += pages
        else:
            v = []
            for _ in range(width(t)):
                if not self.free:
                    raise ValueError("page zero exhausted")
                kind = "[" if name in self.slow else "A" if pointer else ""
                reg = next((x for x in self.free if x.startswith(kind)), self.free[0])
                self.free.remove(reg)
                v.append(reg)
            self.env[name] = t, tuple(v)
            if val is not None:
                self.assign(name, val)

    def begin(self, s):
        """Give a variable, or each element of an array, its first value."""
        _, name, t, n, val = s
        if n is None:
            return self.assign(name, val)
        n_, sign = (val[1], -1) if isinstance(val, tuple) and val[0] == "neg" else (val, 1)
        if not isinstance(n_, int):
            raise ValueError("the elements of an array begin with a number")
        v = (sign * n_ & 256 ** width(t) - 1).to_bytes(width(t), "little")
        page, left = self.lookup(name)[1][0], n * width(t)
        while left > 0:
            self.move(("A6",), (min(left, 256) - 1,))
            self.select(page)
            again = self.label()
            self.mark(again)
            ops = []
            for byte in reversed(v):
                ops += [*self.load(byte), "ST [A6]", "ADD A6", "SUBK.ST 1"]
            # The first element ends the loop with a borrow.
            self.emit(*ops, "BW2 " + again)
            page, left = page + 1, left - 256

    def demote(self, globals, procs):
        """Move the globals that these procedures use least to page zero.

        A register is two to three times faster than page zero. Local
        variables of procedures that do not call each other share registers,
        so one left to them serves many. A use in a loop counts four times, and
        that of a local variable with the same name not at all.
        """
        freq = Counter()

        def weigh(node, times, own):
            if node and node[0] in ("while", "repeat", "for"):
                times *= 4
            for x in node:
                if isinstance(x, str) and x not in own:
                    freq[x] += times
                elif isinstance(x, (tuple, list)):
                    weigh(x, times, own)

        for p in procs:
            body = getattr(p, "body", ())
            own = {name for name, _ in getattr(p, "args", ())}
            own |= {x[1] for x in walk(body) if x and x[0] == "decl"}
            weigh(body, 1, own)
        cells = 0
        scalars = [s for _, s in globals if s[3] is None and s[2] in TYPES]
        for s in sorted(scalars, key=lambda s: -freq[s[1]]):
            cells += width(s[2])
            if cells > GLOBAL_REGISTERS:
                self.slow.add(s[1])

    def compile_proc(self, name):
        if name in self.frames:
            return
        if name in self.active:
            raise ValueError("recursive call to " + name)
        self.active.add(name)
        p = self.procs[name]
        self.line = p.line
        names = self.common_names if p.common else self.global_names
        try:
            near = {n for n in names if self.homes.get(n) == self.file_of(p.line)}
            body, counters = self.meaning.procedure(p, names, near)
        except ValueError:
            self.line = self.meaning.line or p.line
            raise
        p = replace(p, body=body)
        nodes = list(walk(p.body))
        calls = list(
            dict.fromkeys(
                x[1]
                for x in nodes
                if len(x) > 1 and x[0] == "call" and x[1] in self.procs
            )
        )
        if "main" in calls:
            raise ValueError("cannot call main")
        if p.common:
            for child in calls:
                if child not in self.externals and not self.procs[child].common:
                    raise ValueError(f"{child} belongs to one segment only")
        for child in calls:
            self.compile_proc(child)
        depth = max((self.frames[c]["depth"] + 1 for c in calls), default=0)
        if depth > 16:
            raise ValueError("call depth exceeds 16")
        self.line = p.line
        self.outer = self.common_env if p.common else self.global_env
        self.env = self.outer.copy()
        self.free = [
            x
            for x in self.global_free
            if all(x not in self.frames[c]["used"] for c in calls)
        ]
        self.groups = []
        self.temp = self.high = 0
        self.mark("fn_" + name)
        self.product_regs = ()
        self.table_calls = False
        self.loops = []
        if (
            self.opt == 2
            and len(self.free) > 48
            and not self.free[8].startswith("[")
            and any(
                x and (x[0] == "*" or x[0] == "call" and x[1] == "mulwide")
                for x in nodes
            )
            and (
                "fixed" in [t for _, t in p.args]
                or any(
                    len(x) == 5 and x[0] == "decl" and x[2] == "fixed" for x in nodes
                )
                or any(map(widened, nodes))
            )
        ):
            self.product_regs = tuple(self.free[:9])
            self.free = self.free[9:]
        pointers = [
            x[2]
            for x in nodes
            if len(x) == 3 and x[0] == "index" and isinstance(x[2], str)
        ]
        for a, t in p.args:
            self.declare(("decl", a, t, None, None), a in pointers)
        decls = [x for x in nodes if len(x) == 5 and x[0] == "decl"]
        for s in counters:
            decls.append(s)
            self.env.pop(s[1], None)
        freq = Counter(y for x in nodes for y in x if isinstance(y, str))
        if self.opt == 2:
            decls.sort(
                key=lambda x: 0 if x[2] == "const" or x[3] is not None else -freq[x[1]]
            )
        for s in decls:
            if s[2] == "const" or s[3] is not None:
                self.declare(s)
            else:
                self.declare((*s[:4], None), s[1] in pointers)
        self.proc = p
        self.result = ()
        if p.result:
            if not returns(p.body):
                raise ValueError("missing return in " + name)
            last = p.body[-1][1]
            if (
                self.safe
                and len([n for n in nodes if n and n[0] == "return"]) == 1
                and last[0] == "return"
                and isinstance(last[1], str)
                and last[1] not in self.global_env
                and self.lookup(last[1])[0] == p.result
                and isinstance(self.lookup(last[1])[1][0], str)
            ):
                self.result = self.lookup(last[1])[1]
                self.decisions.append("return coalescing")
            else:
                self.result = self.scratch(width(p.result))
                self.free = self.free[len(self.result) :]
        self.temp = self.high = 0
        # A shared kernel only lives for the duration of a call. Give it
        # a disjoint prefix of this frame and reuse it across call sites.
        self.kernels = {}
        self.shared_ops = set()
        if (
            self.opt == 2
            and len(self.free) >= 48
            and len(self.procs) < 16
            and any(t in SIGNED for t, _ in self.env.values())
        ):
            counts = Counter(x[0] for x in nodes if x and isinstance(x[0], str))
            self.shared_ops = {op for op in ("*", "/", "mod") if counts[op] > 1}
        self.kernel_base = 0
        if self.shared_ops:
            # Three 4-byte bindings, two magnitudes, wide result,
            # quotient, remainder and one bit counter.
            self.kernel_base = self.temp = self.high = 8 * 4 + 1
        self.exit = self.label()
        # RET is shorter than a jump to the last one.
        self.returning = self.opt and name != "main"
        if not (self.safe and name == "main" and tail_loop(self, p.body)):
            self.block(p.body)
        self.line = p.line
        if self.groups[-1].ops in (["JMP " + self.exit], ["RET"]):
            self.groups.pop()
        if self.safe and p.body and p.body[-1][1][0] == "return":
            self.line = p.body[-1][0]
        self.mark(self.exit)
        self.emit(*(["done:", "JMP done"] if name == "main" else ["RET"]))
        if self.kernels:
            depth = max(1, depth)
            for _, _, _, _, code in self.kernels.values():
                self.groups.extend(code)
        if self.table_calls:
            depth = max(1, depth)
        self.shared_ops = set()
        self.frames[name] = dict(
            args=[self.env[a] for a, _ in p.args],
            result=self.result,
            resultType=p.result,
            used=sorted(set(self.pool) - set(self.free[self.high :])),
            depth=depth,
            variables=self.env,
            declarations={
                s[1]: n for n, s in [*self.globals, *p.body] if s[0] == "decl"
            },
        )
        self.bodies[name] = self.groups
        self.active.remove(name)

    def lookup(self, name):
        if name not in self.env:
            raise ValueError("unknown name " + name)
        return self.env[name]
